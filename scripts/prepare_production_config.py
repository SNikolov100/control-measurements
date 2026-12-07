import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

AWS_REGION = "eu-north-1"
CONFIG_DIR = Path("/etc/control-measurements")

APPLICATION_SECRET_ID = "control-measurements/production/application"
DATABASE_ADMIN_SECRET_ID = "control-measurements/production/database-admin"

APPLICATION_KEYS = (
    "DJANGO_SECRET_KEY",
    "DB_PASSWORD",
    "REDIS_PASSWORD",
    "SMTP_USERNAME",
    "SMTP_PASSWORD",
    "CLOUDINARY_CLOUD_NAME",
    "CLOUDINARY_API_KEY",
    "CLOUDINARY_API_SECRET",
)

DATABASE_ADMIN_KEYS = (
    "POSTGRES_ADMIN_USER",
    "POSTGRES_ADMIN_PASSWORD",
)


def get_secret(secret_id: str) -> dict:
    result = subprocess.run(
        [
            "/snap/bin/aws",
            "secretsmanager",
            "get-secret-value",
            "--secret-id", secret_id,
            "--region", AWS_REGION,
            "--output", "json",
            "--no-cli-pager",
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )

    response = json.loads(result.stdout)
    return json.loads(response["SecretString"])


def validate_secret(secret: dict, required_keys: tuple) -> None:
    if not isinstance(secret, dict):
        raise ValueError("Secret must be a JSON object.")

    for key in required_keys:
        value = secret.get(key)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Missing or invalid secret key: {key}")


def build_application_config(
    secret: dict,
    *,
    image: str,
    domain: str,
    default_from_email: str,
) -> dict[str, str]:

    redis_password = secret["REDIS_PASSWORD"]

    return {
        # Docker Compose
        "CM_IMAGE": image,
        "CM_ENV_FILE": "/etc/control-measurements/.env.production",
        "CM_REDIS_PLATFORM": "linux/arm64",
        "CM_NGINX_PLATFORM": "linux/arm64",

        # Django
        "DJANGO_ENV": "production",
        "DJANGO_SECRET_KEY": secret["DJANGO_SECRET_KEY"],
        "DJANGO_DEBUG": "False",
        "DJANGO_MAINTENANCE_MODE": "False",
        "DJANGO_ALLOWED_HOSTS": domain,
        "DJANGO_CSRF_TRUSTED_ORIGINS": f"https://{domain}",
        "PUBLIC_BASE_URL": f"https://{domain}",

        # PostgreSQL
        "DB_NAME": "control_measurements",
        "DB_USER": "cm_app",
        "DB_PASSWORD": secret["DB_PASSWORD"],
        "DB_HOST": "db",
        "DB_PORT": "5432",

        # Email / Mailjet
        "EMAIL_MODE": "smtp",
        "SMTP_HOST": "in-v3.mailjet.com",
        "SMTP_PORT": "587",
        "SMTP_USERNAME": secret["SMTP_USERNAME"],
        "SMTP_PASSWORD": secret["SMTP_PASSWORD"],
        "DEFAULT_FROM_EMAIL": default_from_email,

        # Celery / Redis
        "REDIS_PASSWORD": redis_password,
        "CELERY_BROKER_URL": f"redis://:{redis_password}@redis:6379/0",
        "CELERY_RESULT_BACKEND": f"redis://:{redis_password}@redis:6379/1",

        # Cloudinary
        "USE_CLOUDINARY": "True",
        "CLOUDINARY_CLOUD_NAME": secret["CLOUDINARY_CLOUD_NAME"],
        "CLOUDINARY_API_KEY": secret["CLOUDINARY_API_KEY"],
        "CLOUDINARY_API_SECRET": secret["CLOUDINARY_API_SECRET"],
    }


def build_redis_config(password: str) -> str:
    if not re.fullmatch(r"[a-f0-9]{64}", password):
        raise ValueError("Invalid Redis password format.")

    return (
        "bind 0.0.0.0\n"
        "port 6379\n"
        "protected-mode yes\n"
        "\n"
        f"requirepass {password}\n"
        "\n"
        "dir /data\n"
        "appendonly yes\n"
        "appendfsync everysec\n"
        "\n"
        "maxmemory 128mb\n"
        "maxmemory-policy noeviction\n"
    )


def build_env_content(config: dict[str, str]) -> str:
    lines = []

    for key, value in config.items():
        if not re.fullmatch(r"[A-Z_][A-Z0-9_]*", key):
            raise ValueError("Invalid environment variable name.")

        if not isinstance(value, str):
            raise ValueError(f"Invalid value type: {key}")

        if any(
            char in "'\\" or ord(char) < 32 or ord(char) == 127
            for char in value
        ):
            raise ValueError(f"Unsupported characters in: {key}")

        lines.append(f"{key}='{value}'")

    return "\n".join(lines) + "\n"


def write_config(
    path: Path,
    content: str,
    *,
    mode: int = 0o600,
    gid: int = 0,
) -> None:

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            delete=False,
        ) as temp_file:

            temp_path = Path(temp_file.name)

            os.fchown(temp_file.fileno(), 0, gid)
            os.fchmod(temp_file.fileno(), mode)

            temp_file.write(content)
            temp_file.flush()
            os.fsync(temp_file.fileno())

        os.replace(temp_path, path)

    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepare Control Measurements production configuration."
    )

    parser.add_argument("--image", required=True)
    parser.add_argument("--domain", required=True)
    parser.add_argument("--from-email", required=True)
    parser.add_argument("--redis-gid", required=True, type=int)

    return parser.parse_args()


def validate_args(args: argparse.Namespace) -> None:
    domain_pattern = (
        r"(?=.{1,253}$)"
        r"(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}"
        r"[a-zA-Z0-9])?\.)+"
        r"[a-zA-Z]{2,63}"
    )

    if not re.fullmatch(domain_pattern, args.domain):
        raise ValueError("Invalid domain.")

    image_pattern = (
        r"[0-9]{12}\.dkr\.ecr\.eu-north-1\.amazonaws\.com/"
        r"[a-z0-9][a-z0-9._/-]*"
        r"(?::[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,127}"
        r"|@sha256:[a-f0-9]{64})"
    )

    if not re.fullmatch(image_pattern, args.image):
        raise ValueError("Invalid ECR image.")

    if args.image.endswith(":latest"):
        raise ValueError("The latest image tag is not allowed.")

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", args.from_email):
        raise ValueError("Invalid sender email.")

    if not 0 < args.redis_gid < 2**32 - 1:
        raise ValueError("Invalid Redis group ID.")


def main() -> int:
    args = parse_args()

    if sys.platform != "linux" or os.geteuid() != 0:
        print(
            "This script must run as root on Linux.",
            file=sys.stderr,
        )
        return 1

    stage = "Validating arguments"

    try:
        validate_args(args)

        stage = "Retrieving AWS secrets"

        application_secret = get_secret(APPLICATION_SECRET_ID)
        database_admin_secret = get_secret(DATABASE_ADMIN_SECRET_ID)

        stage = "Validating secrets"

        validate_secret(application_secret, APPLICATION_KEYS)
        validate_secret(database_admin_secret, DATABASE_ADMIN_KEYS)

        stage = "Building configuration"

        redis_content = build_redis_config(
            application_secret["REDIS_PASSWORD"]
        )

        application_config = build_application_config(
            application_secret,
            image=args.image,
            domain=args.domain.lower(),
            default_from_email=args.from_email,
        )

        database_admin_config = {
            key: database_admin_secret[key]
            for key in DATABASE_ADMIN_KEYS
        }

        application_content = build_env_content(application_config)
        database_admin_content = build_env_content(database_admin_config)

        stage = "Writing configuration files"

        write_config(
            CONFIG_DIR / ".env.production",
            application_content,
        )

        write_config(
            CONFIG_DIR / ".env.db-admin",
            database_admin_content,
        )

        write_config(
            CONFIG_DIR / "redis.conf",
            redis_content,
            mode=0o640,
            gid=args.redis_gid,
        )

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
    ):
        print(
            f"Production configuration failed: {stage}.",
            file=sys.stderr,
        )
        return 1

    print("Production configuration prepared successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
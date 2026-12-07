\set ON_ERROR_STOP on

\getenv app_user DB_USER
\getenv app_password DB_PASSWORD
\getenv db_name POSTGRES_DB

BEGIN;

CREATE ROLE :"app_user"
    WITH LOGIN
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS
    PASSWORD :'app_password';

ALTER DATABASE :"db_name" OWNER TO :"app_user";

COMMIT;

\unset app_password
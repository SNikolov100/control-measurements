from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from accounts.validators import validate_username_no_at, validate_date_of_birth
from calendar import monthrange
from datetime import timedelta
from django.utils import timezone
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from accounts.access import get_access_state
from test_utils.base import BaseTestCase
from test_utils.factories import create_employee_user
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken


class UsernameValidatorTests(SimpleTestCase):
    def test_accepts_usernames_without_at(self):
        valid_usernames = ('boris', 'boris_test', 'boris123')
        for username in valid_usernames:
            with self.subTest(username=username):
                self.assertIsNone(validate_username_no_at(username))

    def test_rejects_usernames_with_at(self):
       invalid_usernames = ('boris@', 'boris_@test', '@boris123')
       for username in invalid_usernames:
           with self.subTest(username=username):
                with self.assertRaises(ValidationError) as context:
                   validate_username_no_at(username)
                self.assertEqual(context.exception.code, 'invalid_username')



class DateOfBirthValidatorTests(SimpleTestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.age_limit = self.years_ago(16)

    def years_ago(self, years):
        year = self.today.year - years
        day = min(self.today.day, monthrange(year, self.today.month)[1])
        return self.today.replace(year=year, day=day)

    def test_rejects_age_of_5(self):
        birth_date = self.years_ago(5)
        with self.assertRaises(ValidationError):
            validate_date_of_birth(birth_date)

    def test_rejects_age_just_below_16(self):
        birth_date = self.age_limit + timedelta(days=1)
        with self.assertRaises(ValidationError) as context:
            validate_date_of_birth(birth_date)
        self.assertEqual(context.exception.code, 'minimum_age')

    def test_accepts_age_of_exactly_16(self):
        self.assertIsNone(validate_date_of_birth(self.age_limit))

    def test_accepts_age_just_above_16(self):
        birth_date = self.age_limit - timedelta(days=1)
        self.assertIsNone(validate_date_of_birth(birth_date))

    def test_rejects_future_date_of_birth(self):
        birth_date = self.today + timedelta(days=1)
        with self.assertRaises(ValidationError) as context:
            validate_date_of_birth(birth_date)
        self.assertEqual(context.exception.code, 'future_date_of_birth')


class EmployeeAccessTests(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user, cls.employee = create_employee_user(username='test_employee')

    def test_inactive_employee_loses_html_access(self):
        self.client.force_login(self.user)
        url = reverse('inspections:list')
        self.assertEqual(get_access_state(self.user), 'ready')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.employee.deactivate('Test deactivation')
        response = self.client.get(url)
        self.assertRedirects(response, reverse('core:home'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active)
        self.assertEqual(get_access_state(self.user), 'employee_inactive')

    def test_inactive_employee_loses_jwt_access(self):
        refresh = RefreshToken.for_user(self.user)
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        url = reverse('api-inspection-list')
        response = client.get(url)
        self.assertEqual(response.status_code, 200)
        self.employee.deactivate('Test deactivation')
        response = client.get(url)
        self.assertEqual(response.status_code, 403)
        response = APIClient().post(reverse('token_refresh'), {'refresh': str(refresh)}, format='json')
        self.assertEqual(response.status_code, 401)



class TokenBlacklistTests(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user, cls.employee = create_employee_user(username='test_employee')

    def test_refresh_rotation_blacklists_old_token(self):
        refresh = RefreshToken.for_user(self.user)
        old_token = str(refresh)
        client = APIClient()
        url = reverse('token_refresh')
        response = client.post(url, {'refresh': old_token}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        new_token = response.data['refresh']
        self.assertNotEqual(old_token, new_token)
        self.assertTrue(BlacklistedToken.objects.filter(token__jti=refresh['jti']).exists())
        response = client.post(url, {'refresh': old_token}, format='json')
        self.assertEqual(response.status_code, 401)
        response = client.post(url, {'refresh': new_token}, format='json')
        self.assertEqual(response.status_code, 200)
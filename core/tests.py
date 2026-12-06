from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, override_settings
from core.validators import phone_validator, hex_color_validator, validate_uploaded_image, MAX_IMAGE_SIZE
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from core.models import Specialty
from test_utils.base import BaseTestCase
from test_utils.factories import create_superuser, create_specialty


class PhoneValidatorTests(SimpleTestCase):
    def test_accepts_valid_phone_numbers(self):
        valid_number = '0888123456'
        self.assertIsNone(phone_validator(valid_number))

    def test_rejects_invalid_phone_numbers(self):
        invalid_numbers = ('123456', '0888abc456', '++359888123456', '0888@123456', 'phone', '', '1' * 26)

        for phone in invalid_numbers:
            with self.subTest(phone=phone):
                with self.assertRaises(ValidationError) as context:
                    phone_validator(phone)
                self.assertEqual(context.exception.code, 'invalid_phone_number')


class HexColorValidatorTests(SimpleTestCase):
    def test_accepts_valid_hex_colors(self):
        valid_color = '#1afF0B'
        self.assertIsNone(hex_color_validator(valid_color))

    def test_rejects_invalid_hex_colors(self):
        invalid_colors = ('FFFFFF', '#FFF', '#FFFFFF00', '#GG0000', 'red', '')
        for color in invalid_colors:
            with self.subTest(color=color):
                with self.assertRaises(ValidationError) as context:
                    hex_color_validator(color)
                self.assertEqual(context.exception.code, 'invalid_hex_color')


class ImageValidatorTests(SimpleTestCase):
    def test_accepts_valid_image_extension(self):
        image = SimpleUploadedFile('test.JPG', b'test')
        self.assertIsNone(validate_uploaded_image(image))

    def test_rejects_invalid_image_extensions(self):
        invalid_names = ('test.gif', 'test.svg', 'test.pdf', 'test', 'test.jpg.exe')
        for name in invalid_names:
            with self.subTest(name=name):
                image = SimpleUploadedFile(name, b'test')
                with self.assertRaises(ValidationError):
                    validate_uploaded_image(image)

    def test_accepts_maximum_image_size(self):
        image = SimpleUploadedFile('test.jpg', b'0' * MAX_IMAGE_SIZE)
        self.assertIsNone(validate_uploaded_image(image))

    def test_rejects_image_above_maximum_size(self):
        image = SimpleUploadedFile('test.jpg', b'0' * (MAX_IMAGE_SIZE + 1))
        with self.assertRaises(ValidationError):
            validate_uploaded_image(image)


class SpecialtyDeleteTests(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = create_superuser()
        cls.specialty = create_specialty()

    def setUp(self):
        self.client.force_login(self.admin)
        self.url = reverse('core:specialty-delete', args=[self.specialty.pk])

    def test_rejects_deletion_without_confirmation(self):
        response = self.client.post(self.url, {})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].has_error('confirm', 'required'))
        self.assertTrue(Specialty.objects.filter(pk=self.specialty.pk).exists())

    def test_deletes_with_confirmation(self):
        response = self.client.post(self.url, {'confirm': True})
        self.assertRedirects(response, reverse('core:specialty-list'))
        self.assertFalse(Specialty.objects.filter(pk=self.specialty.pk).exists())


@override_settings(MAINTENANCE_MODE=True)
class MaintenanceModeTests(SimpleTestCase):

    def test_blocks_html_requests(self):
        response = self.client.get(reverse('public:contacts'))
        self.assertEqual(response.status_code, 503)
        self.assertTemplateUsed(response, 'errors/503.html')
        self.assertIn('no-store', response['Cache-Control'])

    def test_blocks_api_requests(self):
        response = self.client.post('/api/token/', {})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response['Content-Type'], 'application/json')
        self.assertIn('no-store', response['Cache-Control'])
from django import forms


class PersonPhotoInput(forms.ClearableFileInput):
    template_name = 'accounts/widgets/person_photo.html'

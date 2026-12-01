from django.db import transaction
from accounts.models import Person
from functools import partial
from django.core.exceptions import PermissionDenied
from django.core.files.uploadedfile import UploadedFile
from .access import get_access_state

@transaction.atomic
def register_user(form):
    user = form.save(commit=False)
    person = Person.objects.create(
        email=form.cleaned_data['email'],
        login_email_reserved=True
    )
    user.person = person
    user.save()
    return user


def delete_unused_person_photo(photo_name: str):
    if not photo_name:
        return

    is_used = Person.objects.filter(photo=photo_name).exists()
    if is_used:
        return

    storage = Person._meta.get_field('photo').storage
    storage.delete(photo_name)


@transaction.atomic
def update_my_profile(*, user, form) -> Person:
    if not user.is_authenticated or not user.is_active or not user.person_id or get_access_state(user) != 'ready' or form.instance.pk != user.person_id:
        raise PermissionDenied

    person = Person.objects.select_for_update().get(pk=user.person_id)
    old_photo_name = person.photo.name if person.photo else None
    person.phone = form.cleaned_data['phone']
    person.date_of_birth = form.cleaned_data['date_of_birth']
    person.address = form.cleaned_data['address']
    fields_to_update = ['phone', 'date_of_birth', 'address']
    new_photo = form.cleaned_data['photo']

    if new_photo is False:
        person.photo = None
        fields_to_update.append('photo')

    elif isinstance(new_photo, UploadedFile):
        person.photo = new_photo
        fields_to_update.append('photo')

    person.save(update_fields=fields_to_update)
    new_photo_name = person.photo.name if person.photo else None

    if old_photo_name and old_photo_name != new_photo_name:
        transaction.on_commit(partial(delete_unused_person_photo, old_photo_name), robust=True)

    return person

from django.db import migrations


def backfill_profiles(apps, schema_editor):
    User = apps.get_model("auth", "User")
    Group = apps.get_model("auth", "Group")
    Profile = apps.get_model("accounts", "Profile")

    grupo_usuario, _ = Group.objects.get_or_create(name="Usuario")
    grupo_admin, _ = Group.objects.get_or_create(name="Administrador")

    for user in User.objects.all():
        profile, created = Profile.objects.get_or_create(user=user)
        if user.is_superuser:
            if created:
                profile.role = "administrador"
                profile.save(update_fields=["role"])
            user.groups.add(grupo_admin)
        else:
            user.groups.add(grupo_usuario)


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(backfill_profiles, migrations.RunPython.noop),
    ]

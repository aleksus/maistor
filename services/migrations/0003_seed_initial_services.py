from django.db import migrations

SERVICE_CATALOG = {
    "ВиК услуги": [
        "Ремонт на водопровод",
        "Ремонт на канализация",
        "Монтаж на смесители",
        "Монтаж на санитария",
    ],
    "Електроуслуги": [
        "Ремонт на електрическа инсталация",
        "Монтаж на осветление",
        "Монтаж на контакти и ключове",
        "Подмяна на електрическо табло",
    ],
    "Ремонт и довършителни работи": [
        "Ремонт на баня",
        "Ремонт на кухня",
        "Полагане на плочки",
        "Шпакловка и мазилка",
    ],
    "Бояджийски услуги": [
        "Боядисване на стени и тавани",
        "Лепене на тапети",
        "Боядисване на фасади",
    ],
    "Дърводелски услуги": [
        "Монтаж на врати",
        "Ремонт на мебели",
        "Изработка на мебели",
        "Монтаж на ламинат",
    ],
    "Монтажни услуги": [
        "Монтаж на мебели",
        "Монтаж на кухненско обзавеждане",
        "Монтаж на дограма",
    ],
    "Отопление и климатизация": [
        "Монтаж на климатик",
        "Профилактика на климатик",
        "Ремонт на отоплителна инсталация",
    ],
    "Почистване": [
        "Основно почистване",
        "Почистване след ремонт",
        "Почистване на прозорци",
    ],
}


def seed_services(apps, schema_editor):
    ServiceCategory = apps.get_model("services", "ServiceCategory")
    Service = apps.get_model("services", "Service")

    for category_name, service_names in SERVICE_CATALOG.items():
        category, _ = ServiceCategory.objects.using(
            schema_editor.connection.alias
        ).get_or_create(name=category_name)

        for service_name in service_names:
            Service.objects.using(
                schema_editor.connection.alias
            ).get_or_create(
                category=category,
                name=service_name,
            )


class Migration(migrations.Migration):
    dependencies = [
        ("services", "0002_alter_service_options_alter_servicecategory_options"),
    ]

    operations = [
        migrations.RunPython(
            seed_services,
            migrations.RunPython.noop,
        ),
    ]

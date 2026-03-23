"""Seed script: populate plant_species with common houseplants."""
import asyncio

from sqlalchemy import select

from app.database import async_session_maker
from app.models.plant_species import PlantSpecies

SPECIES_DATA = [
    {"common_name": "Монстера", "scientific_name": "Monstera deliciosa", "family": "Ароидные", "water_interval_days": 7, "fertilize_interval_days": 30, "repot_interval_months": 24, "light_requirement": "medium", "temperature_min": 18.0, "temperature_max": 30.0, "description": "Крупное тропическое растение с характерными резными листьями. Одно из самых популярных комнатных растений."},
    {"common_name": "Фикус Бенджамина", "scientific_name": "Ficus benjamina", "family": "Тутовые", "water_interval_days": 7, "fertilize_interval_days": 30, "repot_interval_months": 24, "light_requirement": "bright", "temperature_min": 16.0, "temperature_max": 28.0, "description": "Вечнозелёное дерево с изящными поникающими ветвями и глянцевыми листьями."},
    {"common_name": "Спатифиллум", "scientific_name": "Spathiphyllum", "family": "Ароидные", "water_interval_days": 5, "fertilize_interval_days": 30, "repot_interval_months": 18, "light_requirement": "low", "temperature_min": 16.0, "temperature_max": 27.0, "description": "Неприхотливое растение с тёмно-зелёными листьями и белыми цветками-покрывалами."},
    {"common_name": "Хлорофитум", "scientific_name": "Chlorophytum comosum", "family": "Спаржевые", "water_interval_days": 5, "fertilize_interval_days": 30, "repot_interval_months": 12, "light_requirement": "medium", "temperature_min": 12.0, "temperature_max": 27.0, "description": "Ампельное растение с узкими полосатыми листьями, отлично очищает воздух."},
    {"common_name": "Алоэ вера", "scientific_name": "Aloe vera", "family": "Асфоделовые", "water_interval_days": 14, "fertilize_interval_days": 60, "repot_interval_months": 24, "light_requirement": "bright", "temperature_min": 15.0, "temperature_max": 30.0, "description": "Суккулент с мясистыми листьями, известный лечебными свойствами."},
    {"common_name": "Драцена", "scientific_name": "Dracaena marginata", "family": "Спаржевые", "water_interval_days": 10, "fertilize_interval_days": 30, "repot_interval_months": 24, "light_requirement": "medium", "temperature_min": 16.0, "temperature_max": 28.0, "description": "Элегантное растение с тонким стволом и пучком узких листьев на верхушке."},
    {"common_name": "Фиалка", "scientific_name": "Saintpaulia ionantha", "family": "Геснериевые", "water_interval_days": 4, "fertilize_interval_days": 14, "repot_interval_months": 12, "light_requirement": "medium", "temperature_min": 18.0, "temperature_max": 25.0, "description": "Компактное цветущее растение с бархатистыми листьями и яркими цветками."},
    {"common_name": "Кактус", "scientific_name": "Cactaceae", "family": "Кактусовые", "water_interval_days": 21, "fertilize_interval_days": 60, "repot_interval_months": 36, "light_requirement": "bright", "temperature_min": 10.0, "temperature_max": 35.0, "description": "Суккулент с колючками, запасающий воду. Минимальный уход."},
    {"common_name": "Орхидея Фаленопсис", "scientific_name": "Phalaenopsis", "family": "Орхидные", "water_interval_days": 7, "fertilize_interval_days": 14, "repot_interval_months": 24, "light_requirement": "medium", "temperature_min": 18.0, "temperature_max": 28.0, "description": "Элегантная орхидея с крупными цветками на длинном цветоносе. Цветёт несколько месяцев."},
    {"common_name": "Замиокулькас", "scientific_name": "Zamioculcas zamiifolia", "family": "Ароидные", "water_interval_days": 14, "fertilize_interval_days": 30, "repot_interval_months": 24, "light_requirement": "low", "temperature_min": 15.0, "temperature_max": 28.0, "description": "Неприхотливое растение с толстыми глянцевыми листочками на прямых черешках."},
    {"common_name": "Бегония", "scientific_name": "Begonia", "family": "Бегониевые", "water_interval_days": 5, "fertilize_interval_days": 14, "repot_interval_months": 12, "light_requirement": "medium", "temperature_min": 16.0, "temperature_max": 25.0, "description": "Декоративное растение с яркими асимметричными листьями или обильными цветками."},
    {"common_name": "Пеперомия", "scientific_name": "Peperomia", "family": "Перцевые", "water_interval_days": 7, "fertilize_interval_days": 30, "repot_interval_months": 24, "light_requirement": "medium", "temperature_min": 16.0, "temperature_max": 26.0, "description": "Компактное растение с мясистыми декоративными листьями разнообразных форм и расцветок."},
    {"common_name": "Калатея", "scientific_name": "Calathea", "family": "Марантовые", "water_interval_days": 5, "fertilize_interval_days": 14, "repot_interval_months": 12, "light_requirement": "low", "temperature_min": 18.0, "temperature_max": 26.0, "description": "Тропическое растение с выразительными узорчатыми листьями, складывающимися на ночь."},
    {"common_name": "Традесканция", "scientific_name": "Tradescantia", "family": "Коммелиновые", "water_interval_days": 5, "fertilize_interval_days": 14, "repot_interval_months": 12, "light_requirement": "medium", "temperature_min": 12.0, "temperature_max": 28.0, "description": "Быстрорастущее ампельное растение с полосатыми или пурпурными листьями."},
    {"common_name": "Филодендрон", "scientific_name": "Philodendron", "family": "Ароидные", "water_interval_days": 7, "fertilize_interval_days": 30, "repot_interval_months": 18, "light_requirement": "medium", "temperature_min": 16.0, "temperature_max": 28.0, "description": "Тропическое растение с крупными сердцевидными или рассечёнными листьями."},
    {"common_name": "Потос", "scientific_name": "Epipremnum aureum", "family": "Ароидные", "water_interval_days": 7, "fertilize_interval_days": 30, "repot_interval_months": 18, "light_requirement": "low", "temperature_min": 15.0, "temperature_max": 30.0, "description": "Неприхотливая лиана с пёстрыми сердцевидными листьями, отлично очищает воздух."},
    {"common_name": "Антуриум", "scientific_name": "Anthurium andraeanum", "family": "Ароидные", "water_interval_days": 5, "fertilize_interval_days": 14, "repot_interval_months": 18, "light_requirement": "medium", "temperature_min": 18.0, "temperature_max": 28.0, "description": "Растение с яркими глянцевыми прицветниками красного, розового или белого цвета."},
    {"common_name": "Диффенбахия", "scientific_name": "Dieffenbachia", "family": "Ароидные", "water_interval_days": 5, "fertilize_interval_days": 14, "repot_interval_months": 18, "light_requirement": "medium", "temperature_min": 17.0, "temperature_max": 27.0, "description": "Крупное растение с большими пёстрыми листьями. Сок ядовит — беречь от детей и животных."},
    {"common_name": "Шеффлера", "scientific_name": "Schefflera arboricola", "family": "Аралиевые", "water_interval_days": 7, "fertilize_interval_days": 30, "repot_interval_months": 24, "light_requirement": "bright", "temperature_min": 15.0, "temperature_max": 27.0, "description": "Элегантное деревце с пальчато-сложными глянцевыми листьями."},
    {"common_name": "Крассула (Денежное дерево)", "scientific_name": "Crassula ovata", "family": "Толстянковые", "water_interval_days": 14, "fertilize_interval_days": 60, "repot_interval_months": 24, "light_requirement": "bright", "temperature_min": 12.0, "temperature_max": 28.0, "description": "Суккулент с толстыми округлыми листьями, символ богатства и удачи."},
    {"common_name": "Каланхоэ", "scientific_name": "Kalanchoe blossfeldiana", "family": "Толстянковые", "water_interval_days": 10, "fertilize_interval_days": 30, "repot_interval_months": 18, "light_requirement": "bright", "temperature_min": 15.0, "temperature_max": 28.0, "description": "Цветущий суккулент с яркими соцветиями и мясистыми листьями."},
    {"common_name": "Аспарагус", "scientific_name": "Asparagus setaceus", "family": "Спаржевые", "water_interval_days": 5, "fertilize_interval_days": 14, "repot_interval_months": 12, "light_requirement": "medium", "temperature_min": 14.0, "temperature_max": 25.0, "description": "Изящное растение с воздушными игольчатыми побегами, напоминающими зелёное облако."},
    {"common_name": "Циперус", "scientific_name": "Cyperus alternifolius", "family": "Осоковые", "water_interval_days": 2, "fertilize_interval_days": 14, "repot_interval_months": 12, "light_requirement": "medium", "temperature_min": 16.0, "temperature_max": 26.0, "description": "Влаголюбивое растение с зонтиковидными листьями на длинных стеблях."},
    {"common_name": "Пальма Хамедорея", "scientific_name": "Chamaedorea elegans", "family": "Пальмовые", "water_interval_days": 7, "fertilize_interval_days": 30, "repot_interval_months": 24, "light_requirement": "low", "temperature_min": 16.0, "temperature_max": 27.0, "description": "Компактная комнатная пальма с перистыми листьями, теневыносливая."},
    {"common_name": "Гибискус", "scientific_name": "Hibiscus rosa-sinensis", "family": "Мальвовые", "water_interval_days": 5, "fertilize_interval_days": 14, "repot_interval_months": 12, "light_requirement": "bright", "temperature_min": 16.0, "temperature_max": 30.0, "description": "Кустарник с крупными яркими цветками, цветущий круглый год при хорошем уходе."},
    {"common_name": "Сциндапсус", "scientific_name": "Scindapsus pictus", "family": "Ароидные", "water_interval_days": 7, "fertilize_interval_days": 30, "repot_interval_months": 18, "light_requirement": "medium", "temperature_min": 16.0, "temperature_max": 28.0, "description": "Лиана с бархатистыми листьями серебристо-зелёного цвета."},
    {"common_name": "Плющ", "scientific_name": "Hedera helix", "family": "Аралиевые", "water_interval_days": 5, "fertilize_interval_days": 14, "repot_interval_months": 18, "light_requirement": "medium", "temperature_min": 10.0, "temperature_max": 22.0, "description": "Вьющееся растение с декоративными резными листьями, любит прохладу."},
    {"common_name": "Нефролепис (Папоротник)", "scientific_name": "Nephrolepis exaltata", "family": "Даваллиевые", "water_interval_days": 4, "fertilize_interval_days": 14, "repot_interval_months": 12, "light_requirement": "low", "temperature_min": 16.0, "temperature_max": 25.0, "description": "Пышный папоротник с длинными перистыми вайями, любит влажность."},
    {"common_name": "Маранта", "scientific_name": "Maranta leuconeura", "family": "Марантовые", "water_interval_days": 5, "fertilize_interval_days": 14, "repot_interval_months": 12, "light_requirement": "low", "temperature_min": 18.0, "temperature_max": 27.0, "description": "Растение-молитва: на ночь складывает листья вертикально. Яркий узор на листьях."},
    {"common_name": "Кротон", "scientific_name": "Codiaeum variegatum", "family": "Молочайные", "water_interval_days": 5, "fertilize_interval_days": 14, "repot_interval_months": 18, "light_requirement": "bright", "temperature_min": 18.0, "temperature_max": 28.0, "description": "Яркое растение с пёстрыми кожистыми листьями жёлто-зелёно-красных оттенков."},
]


async def seed() -> None:
    async with async_session_maker() as db:
        for data in SPECIES_DATA:
            existing = await db.execute(
                select(PlantSpecies).where(
                    PlantSpecies.scientific_name == data["scientific_name"]
                )
            )
            if existing.scalar_one_or_none() is None:
                db.add(PlantSpecies(**data))
                print(f"Added: {data['common_name']}")
            else:
                print(f"Exists: {data['common_name']}")
        await db.commit()
        print("Seeding complete!")


if __name__ == "__main__":
    asyncio.run(seed())

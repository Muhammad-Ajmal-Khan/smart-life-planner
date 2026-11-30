"""
Database Seeding Service (app/services/seed_service.py)
Idempotently seeds:
1. The 9 Pakistan-Household Starter Expense Categories (Food, Groceries, Home Rent, Bills,
   Medical, Transport, Education, Shopping, Other).
2. 12 Curated Pakistan Travel Destinations with realistic PKR daily tier benchmarks
   (Economy, Standard, Comfort) and round-trip transport benchmarks (Bus, Car, Air).
"""

from decimal import Decimal
from app.extensions import db
from app.models.budget import Category
from app.models.trip import Destination

STARTER_CATEGORIES = [
    ("Food", "utensils"),
    ("Groceries", "shopping-basket"),
    ("Home Rent", "home"),
    ("Bills", "file-invoice"),
    ("Medical", "medkit"),
    ("Transport", "bus"),
    ("Education", "graduation-cap"),
    ("Shopping", "shopping-bag"),
    ("Other", "tags"),
]

PAKISTAN_DESTINATIONS = [
    {
        "slug": "hunza-valley",
        "name": "Hunza Valley",
        "region": "Gilgit-Baltistan",
        "best_season": "April – October (Cherry Blossom & Autumn Foliage)",
        "recommended_days": 5,
        "altitude_meters": 2438,
        "daily_economy_pkr": Decimal("4500.00"),
        "daily_standard_pkr": Decimal("8500.00"),
        "daily_comfort_pkr": Decimal("16500.00"),
        "transport_bus_pkr": Decimal("9500.00"),
        "transport_car_pkr": Decimal("42000.00"),
        "transport_air_pkr": Decimal("48000.00"),
        "highlights": "Baltit & Altit Forts, Attabad Lake, Passu Cones, Eagle's Nest, Khunjerab Pass",
        "description": (
            "Surrounded by Rakaposhi, Ultar Sar, and the Karakoram peaks, Hunza Valley is Pakistan's premier "
            "mountain destination offering turquoise lakes, historic forts, and world-renowned hospitality."
        ),
        "travel_tips": "Book NATCO/Faisal Movers executive coach or fly to Gilgit Airport; carry warm layers even in summer.",
    },
    {
        "slug": "skardu-deosai",
        "name": "Skardu & Deosai Plains",
        "region": "Gilgit-Baltistan",
        "best_season": "May – September",
        "recommended_days": 6,
        "altitude_meters": 2228,
        "daily_economy_pkr": Decimal("5000.00"),
        "daily_standard_pkr": Decimal("9500.00"),
        "daily_comfort_pkr": Decimal("19000.00"),
        "transport_bus_pkr": Decimal("10500.00"),
        "transport_car_pkr": Decimal("46000.00"),
        "transport_air_pkr": Decimal("46000.00"),
        "highlights": "Shangrila Resort, Upper Kachura Lake, Deosai National Park, Cold Desert, Shigar Fort",
        "description": (
            "Gateway to K2 and the high-altitude Deosai plateau, Skardu combines alpine lakes, high-altitude "
            "sand dunes, and restored heritage palaces in Shigar and Khaplu."
        ),
        "travel_tips": "Direct flights operate to Skardu International Airport; 4x4 jeep rental is required for Deosai Plains.",
    },
    {
        "slug": "swat-kalam-valley",
        "name": "Swat, Malam Jabba & Kalam Valley",
        "region": "Khyber Pakhtunkhwa",
        "best_season": "Year-Round (May–Sept Lush Green; Dec–Feb Snow & Skiing)",
        "recommended_days": 4,
        "altitude_meters": 2000,
        "daily_economy_pkr": Decimal("3800.00"),
        "daily_standard_pkr": Decimal("7200.00"),
        "daily_comfort_pkr": Decimal("14000.00"),
        "transport_bus_pkr": Decimal("4800.00"),
        "transport_car_pkr": Decimal("22000.00"),
        "transport_air_pkr": Decimal("0.00"),
        "highlights": "Malam Jabba Ski Resort, Mahodand Lake, Ushu Forest, Mingora Buddha Heritage, Bahrain",
        "description": (
            "Known as the Switzerland of the East, Swat Valley is easily accessible via the Swat Motorway (M-16) "
            "and features dense cedar forests, trout rivers, and alpine glacial lakes."
        ),
        "travel_tips": "Reachable in 4.5 hours from Islamabad via Swat Motorway; ideal for weekend and family trips.",
    },
    {
        "slug": "murree-nathia-gali",
        "name": "Murree & Galyat (Nathia Gali / Ayubia)",
        "region": "Punjab & Khyber Pakhtunkhwa",
        "best_season": "Year-Round",
        "recommended_days": 3,
        "altitude_meters": 2410,
        "daily_economy_pkr": Decimal("3500.00"),
        "daily_standard_pkr": Decimal("6800.00"),
        "daily_comfort_pkr": Decimal("13500.00"),
        "transport_bus_pkr": Decimal("2600.00"),
        "transport_car_pkr": Decimal("11000.00"),
        "transport_air_pkr": Decimal("0.00"),
        "highlights": "Pipeline Track Ayubia, Mukshpuri & Miranjani Peaks, Patriata Chairlift, Mall Road",
        "description": (
            "Pakistan's most accessible pine-covered hill stations just 1.5–2 hours from Islamabad, offering "
            "cool summer breezes, colonial walking trails, and winter snowfall."
        ),
        "travel_tips": "Stay in Nathia Gali or Thandiani for quieter pine views away from weekend traffic.",
    },
    {
        "slug": "naran-kaghan-valley",
        "name": "Naran, Kaghan & Babusar Top",
        "region": "Khyber Pakhtunkhwa",
        "best_season": "June – October",
        "recommended_days": 4,
        "altitude_meters": 2409,
        "daily_economy_pkr": Decimal("4000.00"),
        "daily_standard_pkr": Decimal("7500.00"),
        "daily_comfort_pkr": Decimal("14500.00"),
        "transport_bus_pkr": Decimal("5500.00"),
        "transport_car_pkr": Decimal("24000.00"),
        "transport_air_pkr": Decimal("0.00"),
        "highlights": "Lake Saif-ul-Malook, Lulusar Lake, Babusar Pass (4,173m), Kunhar River Rafting, Lalazar",
        "description": (
            "Famous for the emerald waters of Lake Saif-ul-Malook and the scenic ascent to Babusar Top along "
            "the roaring Kunhar River."
        ),
        "travel_tips": "Check Babusar Pass road status before May or after October due to seasonal snow closure.",
    },
    {
        "slug": "neelum-valley-ajk",
        "name": "Neelum Valley (Keran, Sharda & Arang Kel)",
        "region": "Azad Jammu & Kashmir",
        "best_season": "April – October",
        "recommended_days": 4,
        "altitude_meters": 2554,
        "daily_economy_pkr": Decimal("3800.00"),
        "daily_standard_pkr": Decimal("7000.00"),
        "daily_comfort_pkr": Decimal("13000.00"),
        "transport_bus_pkr": Decimal("4600.00"),
        "transport_car_pkr": Decimal("21000.00"),
        "transport_air_pkr": Decimal("0.00"),
        "highlights": "Arang Kel Meadow, Sharda Ancient University Ruins, Ratti Gali Lake, Kutton Waterfall",
        "description": (
            "Lush forested gorges, wooden Kashmiri cottages, and high alpine meadows perched above the Neelum River."
        ),
        "travel_tips": "Carry your original CNIC for routine entry checkposts in Neelum Valley.",
    },
    {
        "slug": "fairy-meadows",
        "name": "Fairy Meadows & Nanga Parbat Base Camp",
        "region": "Gilgit-Baltistan",
        "best_season": "May – September",
        "recommended_days": 4,
        "altitude_meters": 3300,
        "daily_economy_pkr": Decimal("4200.00"),
        "daily_standard_pkr": Decimal("7800.00"),
        "daily_comfort_pkr": Decimal("14000.00"),
        "transport_bus_pkr": Decimal("8500.00"),
        "transport_car_pkr": Decimal("35000.00"),
        "transport_air_pkr": Decimal("0.00"),
        "highlights": "Nanga Parbat Killer Mountain Viewpoint, Beyal Camp, Raikot Glacier Trek, Wooden Log Cabins",
        "description": (
            "An unforgettable alpine grassland directly facing the 8,126-meter ice wall of Nanga Parbat, "
            "accessible via the thrilling Raikot Bridge jeep track and a 3-hour pine forest trek."
        ),
        "travel_tips": "Factor in mandatory local jeep union charges from Raikot Bridge to Tattu Village.",
    },
    {
        "slug": "lahore-heritage",
        "name": "Lahore Walled City & Mughal Heritage",
        "region": "Punjab",
        "best_season": "October – March",
        "recommended_days": 3,
        "altitude_meters": 217,
        "daily_economy_pkr": Decimal("3200.00"),
        "daily_standard_pkr": Decimal("6500.00"),
        "daily_comfort_pkr": Decimal("14000.00"),
        "transport_bus_pkr": Decimal("3600.00"),
        "transport_car_pkr": Decimal("14000.00"),
        "transport_air_pkr": Decimal("32000.00"),
        "highlights": "Badshahi Mosque, Lahore Fort, Shalimar Gardens, Wagah Border Ceremony, Fort Road Food Street",
        "description": (
            "The cultural and culinary heart of Pakistan, showcasing centuries of Mughal architecture, bustling "
            "bazaars, museums, and legendary Lahori cuisine."
        ),
        "travel_tips": "Use Orange Line Metro Train and Speedo buses for ultra-low-cost city transit.",
    },
    {
        "slug": "karachi-coastal",
        "name": "Karachi Coastal & Heritage Tour",
        "region": "Sindh",
        "best_season": "November – February",
        "recommended_days": 4,
        "altitude_meters": 10,
        "daily_economy_pkr": Decimal("3600.00"),
        "daily_standard_pkr": Decimal("7400.00"),
        "daily_comfort_pkr": Decimal("15500.00"),
        "transport_bus_pkr": Decimal("9000.00"),
        "transport_car_pkr": Decimal("44000.00"),
        "transport_air_pkr": Decimal("38000.00"),
        "highlights": "Hawke's Bay & French Beach, Charna Island Snorkeling, Quaid's Mausoleum, Mohatta Palace, Burns Road",
        "description": (
            "Pakistan's vibrant Arabian Sea metropolis blending sun-drenched beaches, island diving, colonial "
            "stone architecture, and unmatched street food diversity."
        ),
        "travel_tips": "Green Line Express Train or domestic flight offers the best balance for cross-country travelers.",
    },
    {
        "slug": "gwadar-makran-coast",
        "name": "Gwadar, Ormara & Hingol National Park",
        "region": "Balochistan",
        "best_season": "October – March",
        "recommended_days": 4,
        "altitude_meters": 15,
        "daily_economy_pkr": Decimal("4200.00"),
        "daily_standard_pkr": Decimal("8000.00"),
        "daily_comfort_pkr": Decimal("16000.00"),
        "transport_bus_pkr": Decimal("7500.00"),
        "transport_car_pkr": Decimal("32000.00"),
        "transport_air_pkr": Decimal("42000.00"),
        "highlights": "Princess of Hope, Kund Malir Beach, Hammerhead Gwadar, Ormara Turtle Beach, Astola Island",
        "description": (
            "A breathtaking coastal road journey along the Makran Coastal Highway featuring dramatic rock "
            "formations, golden desert cliffs meeting turquoise waters, and Gwadar Peninsula."
        ),
        "travel_tips": "Refuel at Hub/Zero Point and Uthal before entering long stretches of the Makran Coastal Highway.",
    },
    {
        "slug": "chitral-kalash-valley",
        "name": "Chitral, Kalash Valleys & Shandur",
        "region": "Khyber Pakhtunkhwa",
        "best_season": "May – October (Chilam Joshi Festival in May)",
        "recommended_days": 5,
        "altitude_meters": 1500,
        "daily_economy_pkr": Decimal("4000.00"),
        "daily_standard_pkr": Decimal("7600.00"),
        "daily_comfort_pkr": Decimal("14500.00"),
        "transport_bus_pkr": Decimal("6200.00"),
        "transport_car_pkr": Decimal("28000.00"),
        "transport_air_pkr": Decimal("36000.00"),
        "highlights": "Bumburet & Rumbur Kalash Valleys, Tirich Mir Viewpoint, Chitral Gol National Park, Shahi Mosque",
        "description": (
            "Accessible year-round through the Lowari Tunnel, Chitral offers unique ancient Kalash heritage, "
            "Markhor wildlife sightings, and views of the highest Hindu Kush peak, Tirich Mir."
        ),
        "travel_tips": "Respect local customs when photographing residents in Bumburet, Rumbur, and Birir valleys.",
    },
    {
        "slug": "ziarat-quetta",
        "name": "Ziarat Juniper Forest & Quetta Hanna Lake",
        "region": "Balochistan",
        "best_season": "April – November",
        "recommended_days": 3,
        "altitude_meters": 2543,
        "daily_economy_pkr": Decimal("3600.00"),
        "daily_standard_pkr": Decimal("6900.00"),
        "daily_comfort_pkr": Decimal("13500.00"),
        "transport_bus_pkr": Decimal("7200.00"),
        "transport_car_pkr": Decimal("30000.00"),
        "transport_air_pkr": Decimal("39000.00"),
        "highlights": "Quaid-e-Azam Residency Ziarat, Ancient Juniper Forest, Prospect Point, Moola Chotok, Hanna Lake",
        "description": (
            "Home to one of the world's oldest juniper forests and orchards of cherry and apple, Ziarat is "
            "Balochistan's serene highland retreat."
        ),
        "travel_tips": "Try authentic Balochi Sajji and visit local cherry orchards during June harvest season.",
    },
]


def seed_initial_data() -> None:
    """Idempotently seed the 9 default Pakistan household categories and 12 Pakistan destinations."""
    existing_defaults = {
        c.name.lower()
        for c in Category.query.filter(Category.user_id.is_(None)).all()
    }
    for name, icon in STARTER_CATEGORIES:
        if name.lower() not in existing_defaults:
            db.session.add(
                Category(
                    user_id=None,
                    name=name,
                    category_type="expense",
                    icon=icon,
                    is_default=True,
                    is_active=True,
                )
            )

    existing_slugs = {d.slug for d in Destination.query.all()}
    for dest_data in PAKISTAN_DESTINATIONS:
        if dest_data["slug"] not in existing_slugs:
            db.session.add(Destination(**dest_data))

    db.session.commit()

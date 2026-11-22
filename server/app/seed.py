"""Repeatable development fixtures for the catalog domain.

Run with::

    uv run --directory server python -m app.seed

The fixture set is the substrate downstream stories test against (Story 1.2):
50 books across the twelve legal categories, mixed Arabic/French titles,
edition chains with successor relations, and every stock state represented.
The seed is idempotent — natural keys (category/author/edition slugs) are looked
up first, so a second run changes nothing and writes no new change-log rows.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.catalog import Author, Category, Edition
from app.models.enums import AttributionKind, LegalRole, StockState
from app.services import catalog

CATEGORIES: dict[str, tuple[str, str | None, int]] = {
    "civil-law": ("القانون المدني", "Droit civil", 1),
    "obligations": ("الالتزامات والعقود", "Droit des obligations", 2),
    "family": ("مدونة الأسرة", "Code de la famille", 3),
    "commercial": ("القانون التجاري", "Droit commercial", 4),
    "companies": ("قانون الشركات", "Droit des sociétés", 5),
    "labour": ("قانون الشغل", "Droit du travail", 6),
    "civil-procedure": ("المسطرة المدنية", "Procédure civile", 7),
    "criminal": ("القانون الجنائي", "Droit pénal", 8),
    "criminal-procedure": ("المسطرة الجنائية", "Procédure pénale", 9),
    "administrative": ("القانون الإداري", "Droit administratif", 10),
    "constitutional": ("القانون الدستوري", "Droit constitutionnel", 11),
    "tax": ("القانون الضريبي", "Droit fiscal", 12),
}

AUTHORS: dict[str, tuple[str, str | None, str]] = {
    "abdellah-mrabet": (
        "عبد الله المرابط",
        "Abdellah Mrabet",
        "أستاذ القانون المدني بجامعة محمد الخامس، الرباط.",
    ),
    "fatima-zahra-belkacem": (
        "فاطمة الزهراء بلقاسم",
        "Fatima Zahra Belkacem",
        "باحثة في قانون الأسرة والأحوال الشخصية.",
    ),
    "mohamed-bennani": (
        "محمد بناني",
        "Mohamed Bennani",
        "محام بهيئة الدار البيضاء ومؤلف في قانون الأعمال.",
    ),
    "hassan-zouhairi": (
        "حسن الزهيري",
        "Hassan Zouhairi",
        "أستاذ القانون الجنائي وعلم الإجرام.",
    ),
    "ahmed-choukri": (
        "أحمد شكري",
        "Ahmed Choukri",
        "أستاذ القانون الإداري والدستوري.",
    ),
    "souad-hamdawi": (
        "سعاد الحمداوي",
        "Souad Hamdawi",
        "مفتشة الشغل ومؤلفة في قانون الشغل.",
    ),
    "rachid-belmahdi": (
        "رشيد بلمهدي",
        "Rachid Belmahdi",
        "خبير في القانون الضريبي والجبائي.",
    ),
    "mustapha-rami": (
        "مصطفى الرامي",
        "Mustapha Rami",
        "أستاذ المسطرة المدنية بجامعة الحسن الثاني.",
    ),
    "nadia-el-alami": (
        "نادية العلمي",
        "Nadia El Alami",
        "محامية ومؤلفة في القانون العقاري.",
    ),
    "elias-benjelloun": (
        "إلياس بنجلون",
        "Elias Benjelloun",
        "باحث في القانون الدولي الخاص والتحكيم.",
    ),
    "jean-luc-martin": (
        "جان لوك مارتان",
        "Jean-Luc Martin",
        "Professeur de droit des affaires comparé.",
    ),
    "claire-dupont": (
        "كلير دوبون",
        "Claire Dupont",
        "Docteure en droit public, spécialiste des marchés publics.",
    ),
    "sophie-bernard": (
        "صوفي برنار",
        "Sophie Bernard",
        "Consultante en droit fiscal international.",
    ),
    "omar-tazi": (
        "عمر التازي",
        "Omar Tazi",
        "قاض سابق ومؤلف في المسطرة الجنائية.",
    ),
}


@dataclass(frozen=True)
class SeedEdition:
    slug: str
    edition_number: int
    print_date: date
    price_centimes: int
    stock_state: StockState
    isbn: str | None = None
    page_count: int | None = None
    width_mm: int = 170
    height_mm: int = 240


@dataclass(frozen=True)
class SeedWork:
    title_ar: str
    category: str
    authors: tuple[str, ...]
    editions: tuple[SeedEdition, ...]
    title_fr: str | None = None
    description: str | None = None
    attribution_kind: AttributionKind = field(default=AttributionKind.PUBLISHED_BY)
    attribution_name: str | None = None


def _e(
    slug: str,
    number: int,
    year: int,
    month: int,
    price: int,
    stock: StockState,
    *,
    isbn: str | None = None,
    pages: int | None = None,
) -> SeedEdition:
    return SeedEdition(
        slug=slug,
        edition_number=number,
        print_date=date(year, month, 15),
        price_centimes=price,
        stock_state=stock,
        isbn=isbn,
        page_count=pages,
    )


A = StockState.AVAILABLE
ON_ORDER = StockState.ON_ORDER
OOP = StockState.OUT_OF_PRINT

# The legal-structure facet search groups by (FR-6), keyed by the work's first
# edition slug. Unlisted works are doctrine; the map is explicit so the seed
# demonstrates all three sections rather than guessing from titles.
LEGAL_ROLES: dict[str, LegalRole] = {
    # The law itself.
    "code-famille-2019": LegalRole.CODE,
    "code-travail-2020": LegalRole.CODE,
    "procedure-civile-2022": LegalRole.CODE,
    "procedure-penale-2023": LegalRole.CODE,
    "droit-commercial-2021": LegalRole.CODE,
    "droit-administratif-2022": LegalRole.CODE,
    "droit-constitutionnel-2021": LegalRole.CODE,
    "droit-penal-2019": LegalRole.CODE,
    "code-habous-2021": LegalRole.CODE,
    "droit-electoral-2021": LegalRole.CODE,
    "droit-associations-2020": LegalRole.CODE,
    "droit-societes-2023": LegalRole.CODE,
    "droit-arbitrage-2024": LegalRole.CODE,
    # Commentaries and teaching works.
    "code-civil-marocain-2018": LegalRole.COMMENTARY,
    "doc-2020": LegalRole.COMMENTARY,
    "wajiz-civil-2023": LegalRole.COMMENTARY,
    "encyclopedie-procedure-2020": LegalRole.COMMENTARY,
    "commentaire-travail-2022": LegalRole.COMMENTARY,
    "commentaire-obligations-2021": LegalRole.COMMENTARY,
    "precis-societes-2024": LegalRole.COMMENTARY,
    "commentaire-constitution-2024": LegalRole.COMMENTARY,
    "contrats-administratifs-2023": LegalRole.COMMENTARY,
}

SEED_WORKS: tuple[SeedWork, ...] = (
    SeedWork(
        title_ar="القانون المدني المغربي",
        title_fr="Le Code civil marocain",
        category="civil-law",
        authors=("abdellah-mrabet",),
        description=(
            "<p>شرح تحليلي لأحكام القانون المدني المغربي مع الاجتهاد القضائي.</p>"
            "<ul><li>نظرية الالتزام وأحكام العقد</li>"
            "<li>المسؤولية المدنية والتعويض</li></ul>"
        ),
        editions=(
            _e("code-civil-marocain-2018", 1, 2018, 3, 9000, OOP, isbn="9789954120018", pages=520),
            _e("code-civil-marocain-2021", 2, 2021, 5, 10500, OOP, isbn="9789954120117", pages=560),
            _e("code-civil-marocain-2024", 3, 2024, 6, 12000, A, isbn="9789954120193", pages=610),
        ),
    ),
    SeedWork(
        title_ar="شرح قانون الالتزامات والعقود",
        title_fr="Commentaire du Code des obligations et des contrats",
        category="obligations",
        authors=("abdellah-mrabet", "mohamed-bennani"),
        description="قراءة معمّقة في نظرية الالتزام وأحكام العقد والمسؤولية.",
        editions=(
            _e("doc-2020", 1, 2020, 9, 11000, OOP, isbn="9789954120025", pages=640),
            _e("doc-2023", 2, 2023, 10, 13500, A, isbn="9789954120209", pages=700),
        ),
    ),
    SeedWork(
        title_ar="مدونة الأسرة",
        title_fr="Le Code de la famille",
        category="family",
        authors=("fatima-zahra-belkacem",),
        description="المدونة كما صدرت مع آخر التعديلات وملاحظات تطبيقية.",
        editions=(
            _e("code-famille-2019", 1, 2019, 2, 7000, OOP, isbn="9789954120032", pages=320),
            _e("code-famille-2022", 2, 2022, 4, 8000, A, isbn="9789954120216", pages=360),
        ),
    ),
    SeedWork(
        title_ar="القانون التجاري",
        title_fr="Le droit commercial",
        category="commercial",
        authors=("mohamed-bennani", "jean-luc-martin"),
        description="الأعمال التجارية، التاجر، المحل التجاري، والعقود التجارية.",
        editions=(
            _e("droit-commercial-2021", 1, 2021, 1, 10000, OOP, isbn="9789954120049", pages=480),
            _e("droit-commercial-2024", 2, 2024, 2, 11500, A, isbn="9789954120223", pages=510),
        ),
    ),
    SeedWork(
        title_ar="قانون الشركات",
        title_fr="Le droit des sociétés",
        category="companies",
        authors=("mohamed-bennani",),
        description="تكوين الشركات وحكامها وآثارها القانونية.",
        editions=(_e("droit-societes-2023", 1, 2023, 3, 9500, ON_ORDER, isbn="9789954120230", pages=430),),
    ),
    SeedWork(
        title_ar="قانون الشغل",
        title_fr="Le Code du travail",
        category="labour",
        authors=("souad-hamdawi",),
        description="علاقات الشغل الفردية والجماعية مع الاجتهاد القضائي.",
        editions=(
            _e("code-travail-2020", 1, 2020, 8, 8000, OOP, isbn="9789954120056", pages=390),
            _e("code-travail-2023", 2, 2023, 9, 9000, A, isbn="9789954120247", pages=420),
        ),
    ),
    SeedWork(
        title_ar="المسطرة المدنية",
        title_fr="La procédure civile",
        category="civil-procedure",
        authors=("mustapha-rami",),
        description="دعوى الحقوق المدنية ومراحلها أمام المحاكم.",
        editions=(_e("procedure-civile-2022", 1, 2022, 11, 8500, A, isbn="9789954120254", pages=410),),
    ),
    SeedWork(
        title_ar="القانون الجنائي",
        title_fr="Le droit pénal",
        category="criminal",
        authors=("hassan-zouhairi",),
        description="الجرائم والعقوبات وفق القانون الجنائي المغربي.",
        editions=(
            _e("droit-penal-2019", 1, 2019, 6, 8500, OOP, isbn="9789954120063", pages=470),
            _e("droit-penal-2024", 2, 2024, 7, 10000, A, isbn="9789954120261", pages=520),
        ),
    ),
    SeedWork(
        title_ar="المسطرة الجنائية",
        title_fr="La procédure pénale",
        category="criminal-procedure",
        authors=("hassan-zouhairi", "omar-tazi"),
        description="البحث والتحقيق والمحاكمة وطرق الطعن.",
        editions=(_e("procedure-penale-2023", 1, 2023, 5, 9500, A, isbn="9789954120278", pages=450),),
    ),
    SeedWork(
        title_ar="القانون الإداري",
        title_fr="Le droit administratif",
        category="administrative",
        authors=("ahmed-choukri",),
        description="التنظيم الإداري والقرار الإداري والمسؤولية الإدارية.",
        editions=(_e("droit-administratif-2022", 1, 2022, 1, 10000, A, isbn="9789954120285", pages=500),),
    ),
    SeedWork(
        title_ar="القانون الدستوري",
        title_fr="Le droit constitutionnel",
        category="constitutional",
        authors=("ahmed-choukri",),
        description="الدستور ومؤسسات الدولة والرقابة الدستورية.",
        editions=(_e("droit-constitutionnel-2021", 1, 2021, 12, 9000, ON_ORDER, isbn="9789954120292", pages=380),),
    ),
    SeedWork(
        title_ar="القانون الضريبي",
        title_fr="Le droit fiscal",
        category="tax",
        authors=("rachid-belmahdi", "sophie-bernard"),
        description="الضرائب المباشرة وغير المباشرة وإجراءات التحصيل.",
        editions=(
            _e("droit-fiscal-2021", 1, 2021, 4, 12000, OOP, isbn="9789954120070", pages=560),
            _e("droit-fiscal-2024", 2, 2024, 3, 14000, A, isbn="9789954120308", pages=590),
        ),
    ),
    SeedWork(
        title_ar="الوجيز في القانون المدني",
        category="civil-law",
        authors=("abdellah-mrabet",),
        description="ملخص تعليمي للطلبة في أحكام القانون المدني.",
        editions=(_e("wajiz-civil-2023", 1, 2023, 2, 6000, A, isbn="9789954120315", pages=280),),
    ),
    SeedWork(
        title_ar="القانون العقاري",
        title_fr="Le droit immobilier",
        category="civil-law",
        authors=("nadia-el-alami",),
        description="الملكية العقارية والحقوق العينية والتحفيظ.",
        editions=(_e("droit-immobilier-2022", 1, 2022, 6, 9500, A, isbn="9789954120322", pages=440),),
    ),
    SeedWork(
        title_ar="قانون التحفيظ العقاري",
        category="civil-law",
        authors=("nadia-el-alami",),
        description="النظام العقاري المغربي ومساطر التحفيظ.",
        editions=(_e("conservation-fonciere-2020", 1, 2020, 3, 8000, OOP, isbn="9789954120087", pages=350),),
    ),
    SeedWork(
        title_ar="قانون الأسرة في المذهب المالكي",
        category="family",
        authors=("fatima-zahra-belkacem",),
        description="مقارنة بين مدونة الأسرة والفقه المالكي.",
        editions=(_e("famille-malikite-2021", 1, 2021, 9, 7500, A, isbn="9789954120339", pages=330),),
    ),
    SeedWork(
        title_ar="شرح مدونة الشغل",
        category="labour",
        authors=("souad-hamdawi", "mohamed-bennani"),
        description="شرح مادة بمادة لمدونة الشغل.",
        editions=(_e("commentaire-travail-2022", 1, 2022, 2, 9000, ON_ORDER, isbn="9789954120346", pages=400),),
    ),
    SeedWork(
        title_ar="قانون المساهمة",
        category="companies",
        authors=("mohamed-bennani",),
        description="الشركات المساهمة وحكامها المحاسبية والمالية.",
        editions=(_e("droit-societes-anonymes-2024", 1, 2024, 1, 11000, A, isbn="9789954120353", pages=460),),
    ),
    SeedWork(
        title_ar="الجرائم الإلكترونية",
        title_fr="La cybercriminalité",
        category="criminal",
        authors=("hassan-zouhairi", "elias-benjelloun"),
        description="الجريمة المعلوماتية وحماية المعطيات الشخصية.",
        editions=(_e("cybercriminalite-2023", 1, 2023, 6, 9000, A, isbn="9789954120360", pages=340),),
    ),
    SeedWork(
        title_ar="قانون مكافحة الفساد",
        category="criminal",
        authors=("omar-tazi",),
        description="آليات الوقاية من الفساد ومكافحته.",
        editions=(_e("anti-corruption-2022", 1, 2022, 12, 7500, ON_ORDER, isbn="9789954120377", pages=300),),
    ),
    SeedWork(
        title_ar="القانون البيئي",
        title_fr="Le droit de l'environnement",
        category="administrative",
        authors=("ahmed-choukri", "claire-dupont"),
        description="حماية البيئة والمسؤولية عن الأضرار البيئية.",
        editions=(_e("droit-environnement-2021", 1, 2021, 11, 8500, A, isbn="9789954120384", pages=370),),
    ),
    SeedWork(
        title_ar="قانون الصفقات العمومية",
        title_fr="Le droit des marchés publics",
        category="administrative",
        authors=("claire-dupont", "ahmed-choukri"),
        description="إبرام الصفقات العمومية وتنفيذها ومراقبتها.",
        editions=(_e("marches-publics-2024", 1, 2024, 4, 12000, A, isbn="9789954120391", pages=480),),
    ),
    SeedWork(
        title_ar="قانون الجمعيات",
        category="administrative",
        authors=("ahmed-choukri",),
        description="تأسيس الجمعيات وسيرها وتمويلها.",
        editions=(_e("droit-associations-2020", 1, 2020, 7, 6000, OOP, isbn="9789954120094", pages=250),),
    ),
    SeedWork(
        title_ar="القانون البنكي",
        title_fr="Le droit bancaire",
        category="commercial",
        authors=("mohamed-bennani",),
        description="العمليات البنكية والرقابة المصرفية.",
        editions=(_e("droit-bancaire-2023", 1, 2023, 8, 11500, A, isbn="9789954120407", pages=440),),
    ),
    SeedWork(
        title_ar="قانون التأمين",
        title_fr="Le droit des assurances",
        category="commercial",
        authors=("mohamed-bennani", "sophie-bernard"),
        description="عقد التأمين والوسطاء ومراقبة شركات التأمين.",
        editions=(_e("droit-assurances-2022", 1, 2022, 5, 10000, ON_ORDER, isbn="9789954120414", pages=410),),
    ),
    SeedWork(
        title_ar="قانون الملكية الفكرية",
        title_fr="La propriété intellectuelle",
        category="commercial",
        authors=("elias-benjelloun",),
        description="حقوق المؤلف والملكية الصناعية.",
        editions=(_e("propriete-intellectuelle-2024", 1, 2024, 2, 10500, A, isbn="9789954120421", pages=390),),
    ),
    SeedWork(
        title_ar="القانون الدولي الخاص",
        title_fr="Le droit international privé",
        category="civil-law",
        authors=("elias-benjelloun", "jean-luc-martin"),
        description="تنازع القوانين والاختصاص القضائي الدولي.",
        editions=(_e("droit-international-prive-2023", 1, 2023, 11, 12500, A, isbn="9789954120438", pages=520),),
    ),
    SeedWork(
        title_ar="قانون التحكيم",
        title_fr="Le droit de l'arbitrage",
        category="civil-procedure",
        authors=("elias-benjelloun", "mustapha-rami"),
        description="التحكيم الداخلي والدولي وتنفيذ أحكام المحكمين.",
        editions=(_e("droit-arbitrage-2024", 1, 2024, 5, 11000, A, isbn="9789954120445", pages=430),),
    ),
    SeedWork(
        title_ar="شرح القانون الدستوري",
        category="constitutional",
        authors=("ahmed-choukri",),
        description="شرح موسّع لدستور 2011 ومؤسسات الحكامة.",
        editions=(_e("commentaire-constitution-2024", 1, 2024, 8, 10500, A, isbn="9789954120452", pages=500),),
    ),
    SeedWork(
        title_ar="الوسيط في قانون الشركات",
        title_fr="Le précis du droit des sociétés",
        category="companies",
        authors=("jean-luc-martin", "mohamed-bennani"),
        description="مقاربة مقارنة لقانون الشركات المغربي والفرنسي.",
        editions=(_e("precis-societes-2024", 1, 2024, 9, 14000, A, isbn="9789954120469", pages=620),),
    ),
    SeedWork(
        title_ar="منازعات الشغل",
        category="labour",
        authors=("souad-hamdawi", "mustapha-rami"),
        description="المساطر القضائية في النزاعات الفردية والجماعية.",
        editions=(_e("litiges-travail-2022", 1, 2022, 10, 8500, A, isbn="9789954120476", pages=360),),
    ),
    SeedWork(
        title_ar="القانون الجبائي التطبيقي",
        title_fr="Le droit fiscal appliqué",
        category="tax",
        authors=("rachid-belmahdi",),
        description="تطبيقات عملية في الضرائب والمساطر الجبائية.",
        editions=(_e("fiscalite-appliquee-2023", 1, 2023, 4, 13000, ON_ORDER, isbn="9789954120483", pages=540),),
    ),
    SeedWork(
        title_ar="دليل العقود الإدارية",
        category="administrative",
        authors=("claire-dupont",),
        description="صياغة العقود الإدارية وتنفيذها.",
        editions=(_e("contrats-administratifs-2023", 1, 2023, 7, 9500, A, isbn="9789954120490", pages=340),),
    ),
    SeedWork(
        title_ar="قانون حماية المعطيات الشخصية",
        category="criminal",
        authors=("elias-benjelloun", "hassan-zouhairi"),
        description="حماية المعطيات الشخصية والجزاءات المرتبطة بها.",
        editions=(_e("donnees-personnelles-2024", 1, 2024, 10, 9000, A, isbn="9789954120506", pages=310),),
    ),
    SeedWork(
        title_ar="موسوعة المسطرة المدنية",
        title_fr="Encyclopédie de la procédure civile",
        category="civil-procedure",
        authors=("mustapha-rami", "omar-tazi"),
        description="مرجع شامل في المسطرة المدنية والتنفيذ.",
        editions=(
            _e("encyclopedie-procedure-2020", 1, 2020, 4, 15000, OOP, isbn="9789954120100", pages=760),
            _e("encyclopedie-procedure-2024", 2, 2024, 11, 17000, A, isbn="9789954120513", pages=800),
        ),
    ),
    SeedWork(
        title_ar="المسطرة المدنية التطبيقية",
        title_fr="La procédure civile appliquée",
        category="civil-procedure",
        authors=("mustapha-rami",),
        description="نماذج عملية من الدعوى إلى التنفيذ.",
        editions=(_e("procedure-civile-appliquee-2023", 1, 2023, 3, 9500, ON_ORDER, isbn="9789954120520", pages=380),),
    ),
    SeedWork(
        title_ar="الوجيز في قانون الشغل",
        category="labour",
        authors=("souad-hamdawi",),
        description="ملخص مبسّط لعلاقات الشغل والحقوق والواجبات.",
        editions=(_e("wajiz-travail-2024", 1, 2024, 2, 6500, A, isbn="9789954120537", pages=240),),
    ),
    SeedWork(
        title_ar="قانون الشركات المدنية",
        title_fr="Le droit des sociétés civiles",
        category="companies",
        authors=("mohamed-bennani",),
        description="أحكام الشركات المدنية والعقود ذات الطابع المدني.",
        editions=(_e("societes-civiles-2022", 1, 2022, 7, 8500, A, isbn="9789954120544", pages=350),),
    ),
    SeedWork(
        title_ar="الجريمة المنظمة",
        title_fr="La criminalité organisée",
        category="criminal",
        authors=("hassan-zouhairi",),
        description="النصوص الخاصة بمكافحة الجريمة المنظمة والعابرة للحدود.",
        editions=(_e("criminalite-organisee-2024", 1, 2024, 6, 10000, A, isbn="9789954120551", pages=420),),
    ),
    SeedWork(
        title_ar="قانون المالية العامة",
        title_fr="Le droit des finances publiques",
        category="administrative",
        authors=("ahmed-choukri",),
        description="إعداد الميزانية وتنفيذها والرقابة المالية.",
        attribution_kind=AttributionKind.CO_PUBLISHED,
        attribution_name="معهد الدراسات الإدارية",
        editions=(_e("finances-publiques-2023", 1, 2023, 5, 11000, ON_ORDER, isbn="9789954120568", pages=470),),
    ),
    SeedWork(
        title_ar="الجزاءات الاقتصادية",
        title_fr="Les sanctions économiques",
        category="commercial",
        authors=("rachid-belmahdi",),
        description="نظام العقوبات المالية والتجارية وآليات تطبيقها.",
        editions=(_e("sanctions-economiques-2022", 1, 2022, 9, 9000, OOP, isbn="9789954120575", pages=330),),
    ),
    SeedWork(
        title_ar="مدونة الأوقاف",
        title_fr="Le Code des habous",
        category="family",
        authors=("fatima-zahra-belkacem",),
        description="أحكام الوقف وتدبيره ونظارة الأوقاف.",
        editions=(_e("code-habous-2021", 1, 2021, 10, 7500, A, isbn="9789954120582", pages=290),),
    ),
    SeedWork(
        title_ar="قانون الشغل البحري",
        category="labour",
        authors=("souad-hamdawi",),
        description="علاقات الشغل على متن السفن وحماية البحّارة.",
        attribution_kind=AttributionKind.DISTRIBUTED_FOR,
        attribution_name="المكتبة القانونية بالدار البيضاء",
        editions=(_e("travail-maritime-2020", 1, 2020, 6, 8000, OOP, isbn="9789954120599", pages=310),),
    ),
    SeedWork(
        title_ar="قانون المنافسة",
        title_fr="Le droit de la concurrence",
        category="commercial",
        authors=("mohamed-bennani", "jean-luc-martin"),
        description="حماية المنافسة ومراقبة الممارسات المقيدة.",
        editions=(_e("droit-concurrence-2023", 1, 2023, 6, 12000, A, isbn="9789954120605", pages=460),),
    ),
    SeedWork(
        title_ar="القانون الإداري المقارن",
        title_fr="Le droit administratif comparé",
        category="administrative",
        authors=("claire-dupont",),
        description="مقارنة بين النموذجين المغربي والفرنسي.",
        editions=(_e("administratif-compare-2022", 1, 2022, 8, 10500, A, isbn="9789954120612", pages=430),),
    ),
    SeedWork(
        title_ar="قانون الانتخابات",
        title_fr="Le droit électoral",
        category="constitutional",
        authors=("ahmed-choukri",),
        description="تنظيم الانتخابات والطعون الانتخابية.",
        editions=(_e("droit-electoral-2021", 1, 2021, 3, 7000, ON_ORDER, isbn="9789954120629", pages=280),),
    ),
    SeedWork(
        title_ar="قانون التحصيل الجبائي",
        title_fr="Le recouvrement fiscal",
        category="tax",
        authors=("rachid-belmahdi", "sophie-bernard"),
        description="مساطر التحصيل والإنعاش الجبائي.",
        editions=(_e("recouvrement-fiscal-2024", 1, 2024, 4, 12500, A, isbn="9789954120636", pages=500),),
    ),
    SeedWork(
        title_ar="شرح قانون الالتزامات",
        title_fr="Commentaire du droit des obligations",
        category="obligations",
        authors=("abdellah-mrabet",),
        description="شرح معمّق لنظرية الالتزام في القانون المغربي.",
        editions=(
            _e("commentaire-obligations-2021", 1, 2021, 2, 11000, OOP, isbn="9789954120643", pages=580),
            _e("commentaire-obligations-2024", 2, 2024, 1, 13000, A, isbn="9789954120650", pages=640),
        ),
    ),
    SeedWork(
        title_ar="القانون الجنائي الخاص",
        title_fr="Le droit pénal spécial",
        category="criminal",
        authors=("omar-tazi",),
        description="الجرائم الخاصة وعقوباتها في التشريع المغربي.",
        editions=(
            _e("droit-penal-special-2021", 1, 2021, 5, 9500, OOP, isbn="9789954120667", pages=450),
            _e("droit-penal-special-2024", 2, 2024, 9, 11000, A, isbn="9789954120674", pages=490),
        ),
    ),
    SeedWork(
        title_ar="التحكيم التجاري",
        title_fr="L'arbitrage commercial",
        category="civil-procedure",
        authors=("elias-benjelloun",),
        description="اتفاق التحكيم وهيئة التحكيم وتنفيذ الحكم.",
        editions=(
            _e("arbitrage-commercial-2020", 1, 2020, 11, 10000, OOP, isbn="9789954120681", pages=400),
            _e("arbitrage-commercial-2023", 2, 2023, 12, 11500, A, isbn="9789954120698", pages=440),
        ),
    ),
)


@dataclass(frozen=True)
class SeedReport:
    categories_ready: int
    authors_ready: int
    books_created: int
    books_skipped: int
    editions_created: int


def seed_catalog(session: Session, works: tuple[SeedWork, ...] = SEED_WORKS) -> SeedReport:
    """Load the fixture catalog idempotently through the catalog services."""
    categories: dict[str, Category] = {}
    for slug, (name_ar, name_fr, sort_order) in CATEGORIES.items():
        found = session.scalar(select(Category).where(Category.slug == slug))
        categories[slug] = found or catalog.create_category(
            session, slug=slug, name_ar=name_ar, name_fr=name_fr, sort_order=sort_order
        )

    authors: dict[str, Author] = {}
    for slug, (name_ar, name_fr, bio) in AUTHORS.items():
        found = session.scalar(select(Author).where(Author.slug == slug))
        authors[slug] = found or catalog.create_author(
            session, slug=slug, name_ar=name_ar, name_fr=name_fr, bio=bio
        )

    books_created = 0
    books_skipped = 0
    editions_created = 0

    for work in works:
        first_slug = work.editions[0].slug
        if session.scalar(select(Edition.id).where(Edition.slug == first_slug)) is not None:
            books_skipped += 1
            continue

        book = catalog.create_book(
            session,
            title_ar=work.title_ar,
            title_fr=work.title_fr,
            description=work.description,
            category=categories[work.category],
            authors=[authors[slug] for slug in work.authors],
            attribution_kind=work.attribution_kind,
            attribution_name=work.attribution_name,
            legal_role=LEGAL_ROLES.get(first_slug, LegalRole.DOCTRINE),
        )

        editions: list[Edition] = []
        for spec in work.editions:
            editions.append(
                catalog.create_edition(
                    session,
                    book,
                    slug=spec.slug,
                    edition_number=spec.edition_number,
                    print_date=spec.print_date,
                    price_centimes=spec.price_centimes,
                    stock_state=spec.stock_state,
                    isbn=spec.isbn,
                    page_count=spec.page_count,
                    width_mm=spec.width_mm,
                    height_mm=spec.height_mm,
                )
            )

        for index, edition in enumerate(editions):
            catalog.publish_edition(session, edition)
            if index > 0:
                # Each new edition replaces the one before it (newer -> older).
                catalog.set_supersedes(session, edition, editions[index - 1])

        catalog.set_current_edition(session, editions[-1])

        books_created += 1
        editions_created += len(editions)

    session.flush()
    return SeedReport(
        categories_ready=len(categories),
        authors_ready=len(authors),
        books_created=books_created,
        books_skipped=books_skipped,
        editions_created=editions_created,
    )


def main() -> None:  # pragma: no cover - thin CLI wrapper
    from app.db import session_scope

    with session_scope() as session:
        report = seed_catalog(session)

    print(
        "seed: "
        f"{report.categories_ready} categories, {report.authors_ready} authors, "
        f"{report.books_created} books created, {report.books_skipped} skipped, "
        f"{report.editions_created} editions created"
    )


if __name__ == "__main__":  # pragma: no cover
    main()

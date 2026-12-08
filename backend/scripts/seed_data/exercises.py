"""Exercise library used by the demo seed: (title_uz, title_ru, technique_uz, technique_ru)."""

from typing import NamedTuple


class Ex(NamedTuple):
    uz: str
    ru: str
    tip_uz: str
    tip_ru: str


LIBRARY: dict[str, Ex] = {
    # --- Chest ---------------------------------------------------------------------------
    "bench_press": Ex(
        "Gorizontal skameykada shtanga siqish",
        "Жим штанги лёжа",
        "Kuraklarni birlashtiring, oyoqlar polga mahkam tirangan. Shtangani ko'krakning pastki "
        "qismiga tushiring va nazorat bilan yuqoriga siqing.",
        "Сведите лопатки, ноги плотно упираются в пол. Опускайте штангу к низу груди и "
        "подконтрольно выжимайте вверх.",
    ),
    "incline_bench": Ex(
        "Qiya skameykada shtanga siqish",
        "Жим штанги на наклонной скамье",
        "Skameyka 30° burchakda. Shtangani ko'krakning yuqori qismiga tushiring, tirsaklar "
        "45° ostida.",
        "Скамья под углом 30°. Опускайте штангу к верху груди, локти под углом 45°.",
    ),
    "incline_db_press": Ex(
        "Qiya skameykada gantel siqish",
        "Жим гантелей на наклонной скамье",
        "Gantellarni yelka darajasigacha tushiring, yuqorida bir-biriga urmang. Pastda "
        "ko'krak cho'zilishini his qiling.",
        "Опускайте гантели до уровня плеч, вверху не стучите ими. Внизу почувствуйте "
        "растяжение груди.",
    ),
    "db_fly": Ex(
        "Gantellar bilan razvodka",
        "Разводка гантелей лёжа",
        "Tirsaklar biroz bukilgan holda qotadi. Qo'llarni yoy bo'ylab tushiring, faqat ko'krak "
        "mushagi bilan birlashtiring.",
        "Локти слегка согнуты и зафиксированы. Опускайте руки по дуге, сводите только за "
        "счёт грудных мышц.",
    ),
    "dips_chest": Ex(
        "Brusda otjimaniya (ko'krak)",
        "Отжимания на брусьях (грудь)",
        "Tanani biroz oldinga egib turing, tirsaklarni yon tomonga oching. Yelka og'rimaydigan "
        "chuqurlikkacha tushing.",
        "Слегка наклоните корпус вперёд, локти разведите в стороны. Опускайтесь до комфортной "
        "для плеч глубины.",
    ),
    "cable_crossover": Ex(
        "Krossoverda qo'llarni birlashtirish",
        "Сведение рук в кроссовере",
        "Bir qadam oldinga chiqing, gavda biroz egik. Qo'llarni pastga va o'rtaga birlashtiring, "
        "1 soniya ushlab turing.",
        "Сделайте шаг вперёд, корпус слегка наклонён. Сводите руки вниз к центру, задержка "
        "1 секунда.",
    ),
    "pushups": Ex(
        "Polda otjimaniya",
        "Отжимания от пола",
        "Tana to'g'ri chiziqda, qorin taranglashgan. Ko'krak polga deyarli tegguncha tushing.",
        "Тело в одну линию, пресс напряжён. Опускайтесь, пока грудь почти не коснётся пола.",
    ),
    # --- Triceps -------------------------------------------------------------------------
    "close_grip_bench": Ex(
        "Tor ushlashda shtanga siqish",
        "Жим штанги узким хватом",
        "Ushlash yelka kengligida. Tirsaklarni tanaga yaqin olib boring.",
        "Хват на ширине плеч. Локти ведите вдоль корпуса.",
    ),
    "french_press": Ex(
        "Fransuzcha siqish (EZ-shtanga)",
        "Французский жим с EZ-штангой",
        "Yelka qimirlamaydi, faqat tirsakdan buking. Shtangani peshona orqasiga tushiring.",
        "Плечи неподвижны, сгибание только в локтях. Опускайте штангу за лоб.",
    ),
    "triceps_pushdown": Ex(
        "Blokda tritsepsga qo'l yozish",
        "Разгибание рук на блоке",
        "Tirsaklar tanaga yopishgan. Pastda qo'llarni to'liq yozing va tritsepsni qisib turing.",
        "Локти прижаты к корпусу. Внизу полностью выпрямите руки и напрягите трицепс.",
    ),
    "overhead_db_ext": Ex(
        "Bosh ortidan gantel bilan qo'l yozish",
        "Разгибание гантели из-за головы",
        "Gantelni ikki qo'llab ushlang, tirsaklar shiftga qaragan. Bel egilmasin.",
        "Держите гантель двумя руками, локти смотрят в потолок. Не прогибайтесь в пояснице.",
    ),
    # --- Back ----------------------------------------------------------------------------
    "deadlift": Ex(
        "O'lik tortish (stanovaya)",
        "Становая тяга",
        "Bel to'g'ri, shtanga oyoqlarga yaqin harakatlanadi. Harakatni oyoq va dumba bilan "
        "boshlang, qo'llar bilan emas.",
        "Спина прямая, гриф движется близко к ногам. Начинайте движение ногами и ягодицами, "
        "а не руками.",
    ),
    "pullups": Ex(
        "Turnikda tortilish",
        "Подтягивания",
        "Kuraklarni pastga tushirib harakatni boshlang. Iyak turnikdan oshguncha tortiling.",
        "Начинайте движение с опускания лопаток. Подтягивайтесь, пока подбородок не окажется "
        "выше перекладины.",
    ),
    "barbell_row": Ex(
        "Egilgan holda shtanga tortish",
        "Тяга штанги в наклоне",
        "Gavda 45° egik, bel tekis. Shtangani qorin pastiga torting, tirsaklar orqaga.",
        "Корпус наклонён на 45°, спина ровная. Тяните штангу к низу живота, локти назад.",
    ),
    "lat_pulldown": Ex(
        "Yuqori blokni ko'krakka tortish",
        "Тяга верхнего блока к груди",
        "Ko'krakni oldinga chiqaring, dastakni ko'krak yuqorisiga torting. Sekin qaytaring.",
        "Грудь вперёд, тяните рукоять к верху груди. Возвращайте медленно.",
    ),
    "seated_row": Ex(
        "O'tirgan holda gorizontal blok tortish",
        "Тяга горизонтального блока сидя",
        "Gavda qimirlamaydi. Dastakni qoringa torting va kuraklarni birlashtiring.",
        "Корпус неподвижен. Тяните рукоять к животу и сводите лопатки.",
    ),
    "db_row": Ex(
        "Bir qo'l bilan gantel tortish",
        "Тяга гантели одной рукой",
        "Bir qo'l va tizza skameykada. Gantelni belga torting, tanani burmang.",
        "Рука и колено на скамье. Тяните гантель к поясу, не разворачивайте корпус.",
    ),
    "hyperext": Ex(
        "Giperekstenziya",
        "Гиперэкстензия",
        "Gavdani to'g'ri chiziqqacha ko'taring, belni ortiqcha bukmang.",
        "Поднимайте корпус до прямой линии, не переразгибайте поясницу.",
    ),
    # --- Biceps --------------------------------------------------------------------------
    "barbell_curl": Ex(
        "Shtanga bilan bitseps bukish",
        "Подъём штанги на бицепс",
        "Tirsaklar tanaga yaqin va qimirlamaydi. Gavda bilan silkitmang.",
        "Локти прижаты и неподвижны. Не раскачивайте корпус.",
    ),
    "hammer_curl": Ex(
        "Bolg'a ushlashda gantel bukish",
        "Молотковые сгибания",
        "Kaftlar bir-biriga qaragan. Navbatma-navbat yoki birga, sekin tushiring.",
        "Ладони смотрят друг на друга. Поочерёдно или одновременно, опускайте медленно.",
    ),
    "incline_db_curl": Ex(
        "Qiya skameykada gantel bukish",
        "Сгибания с гантелями на наклонной скамье",
        "Qo'llar erkin osilib turadi, pastda bitseps cho'ziladi. Yelka oldinga chiqmasin.",
        "Руки свободно висят, внизу бицепс растягивается. Плечи не выводите вперёд.",
    ),
    "preacher_curl": Ex(
        "Skott skameykasida bukish",
        "Сгибания на скамье Скотта",
        "Qo'lni to'liq yozmang, pastda nazoratni saqlang.",
        "Не разгибайте руку полностью, внизу сохраняйте контроль.",
    ),
    # --- Legs ----------------------------------------------------------------------------
    "squat": Ex(
        "Shtanga bilan o'tirib-turish (prisedaniya)",
        "Приседания со штангой",
        "Oyoqlar yelka kengligida, tizzalar oyoq uchlari yo'nalishida. Sonlar polga parallel "
        "bo'lguncha o'tiring.",
        "Ноги на ширине плеч, колени по направлению носков. Приседайте до параллели бёдер с полом.",
    ),
    "leg_press": Ex(
        "Platformada oyoq siqish",
        "Жим ногами",
        "Bel o'rindiqdan ko'tarilmasin. Tizzalarni yuqorida to'liq qulflamang.",
        "Поясница не отрывается от сиденья. Не блокируйте колени в верхней точке.",
    ),
    "rdl": Ex(
        "Rumincha o'lik tortish",
        "Румынская тяга",
        "Tizzalar biroz bukilgan, tos orqaga ketadi. Son orqasi cho'zilishini his qiling.",
        "Колени слегка согнуты, таз уходит назад. Почувствуйте растяжение задней поверхности "
        "бедра.",
    ),
    "lunges": Ex(
        "Gantellar bilan vypad",
        "Выпады с гантелями",
        "Keng qadam tashlang, orqa tizza polga deyarli tegadi. Gavda tik.",
        "Делайте широкий шаг, заднее колено почти касается пола. Корпус вертикален.",
    ),
    "walking_lunges": Ex(
        "Yurib vypad qilish",
        "Выпады в ходьбе",
        "Har qadamda oldingi tovonga tayanib ko'tariling. Muvozanatni saqlang.",
        "На каждом шаге поднимайтесь, опираясь на пятку передней ноги. Держите равновесие.",
    ),
    "leg_ext": Ex(
        "Trenajyorda oyoq yozish",
        "Разгибание ног в тренажёре",
        "Yuqorida 1 soniya ushlab turing, sekin tushiring.",
        "Задержитесь вверху на 1 секунду, опускайте медленно.",
    ),
    "leg_curl": Ex(
        "Yotgan holda oyoq bukish",
        "Сгибание ног лёжа",
        "Tos skameykaga bosilgan. Tovonlarni dumbaga torting.",
        "Таз прижат к скамье. Тяните пятки к ягодицам.",
    ),
    "calf_raise": Ex(
        "Turgan holda boldirni ko'tarish",
        "Подъём на носки стоя",
        "Pastda to'liq cho'zing, yuqorida 2 soniya qisib turing.",
        "Внизу полностью растяните, вверху задержитесь на 2 секунды.",
    ),
    "bulgarian": Ex(
        "Bolgarcha split-prisedaniya",
        "Болгарские сплит-приседания",
        "Orqa oyoq skameykada. Old oyoqqa tayanib sekin tushing.",
        "Задняя нога на скамье. Опускайтесь медленно с опорой на переднюю ногу.",
    ),
    "hip_thrust": Ex(
        "Shtanga bilan ko'prik (hip thrust)",
        "Ягодичный мост со штангой",
        "Kuraklar skameykada. Tosni yuqoriga ko'taring, dumbani qattiq qisib turing.",
        "Лопатки на скамье. Поднимайте таз вверх, сильно напрягая ягодицы.",
    ),
    "goblet_squat": Ex(
        "Gantel bilan goblet-prisedaniya",
        "Гоблет-приседания",
        "Gantelni ko'krak oldida ushlang. Chuqur o'tiring, ko'krak tik.",
        "Держите гантель у груди. Приседайте глубоко, грудь вертикальна.",
    ),
    "step_ups": Ex(
        "Platformaga chiqish",
        "Зашагивания на платформу",
        "To'liq oyoq kafti bilan platformaga qo'ying va oldingi oyoq kuchi bilan ko'tariling.",
        "Ставьте всю стопу на платформу и поднимайтесь за счёт передней ноги.",
    ),
    # --- Shoulders -----------------------------------------------------------------------
    "ohp": Ex(
        "Turgan holda shtangani boshdan siqish",
        "Армейский жим стоя",
        "Dumba va qorin taranglashgan. Shtangani yuz oldidan to'g'ri yuqoriga siqing.",
        "Ягодицы и пресс напряжены. Выжимайте штангу вверх по прямой перед лицом.",
    ),
    "db_shoulder_press": Ex(
        "O'tirib gantel siqish",
        "Жим гантелей сидя",
        "Bel suyanchiqqa tayangan. Gantellarni quloq darajasigacha tushiring.",
        "Спина прижата к спинке. Опускайте гантели до уровня ушей.",
    ),
    "lateral_raise": Ex(
        "Gantellarni yonga ko'tarish",
        "Махи гантелями в стороны",
        "Tirsaklar biroz bukilgan, yelka darajasigacha ko'taring. Silkitmang.",
        "Локти слегка согнуты, поднимайте до уровня плеч. Без рывков.",
    ),
    "rear_delt_fly": Ex(
        "Egilib orqa deltaga razvodka",
        "Разводка в наклоне на заднюю дельту",
        "Gavda polga deyarli parallel. Qo'llarni yonga, kuraklarni birlashtirmasdan ko'taring.",
        "Корпус почти параллелен полу. Разводите руки в стороны, не сводя лопатки.",
    ),
    "face_pull": Ex(
        "Arqonni yuzga tortish (face pull)",
        "Тяга каната к лицу",
        "Arqonni ko'z darajasiga torting, qo'llarni yonga ajrating.",
        "Тяните канат к уровню глаз, разводя руки в стороны.",
    ),
    "upright_row": Ex(
        "Shtangani iyakka tortish",
        "Тяга штанги к подбородку",
        "Keng ushlash, tirsaklar yetakchi. Yelka og'risa, amplitudani qisqartiring.",
        "Широкий хват, ведут локти. При дискомфорте в плечах сократите амплитуду.",
    ),
    "shrugs": Ex(
        "Gantellar bilan yelka qisish (shrag)",
        "Шраги с гантелями",
        "Yelkalarni to'g'ri yuqoriga ko'taring, aylantirmang.",
        "Поднимайте плечи строго вверх, не вращайте ими.",
    ),
    # --- Core ----------------------------------------------------------------------------
    "plank": Ex(
        "Planka",
        "Планка",
        "Tana to'g'ri chiziqda, dumba ko'tarilmasin. Bir tekis nafas oling.",
        "Тело в одну линию, таз не поднимайте. Дышите ровно.",
    ),
    "side_plank": Ex(
        "Yon planka",
        "Боковая планка",
        "Tirsak yelka ostida, tos tushmasin. Har tomonga bir xil vaqt.",
        "Локоть под плечом, таз не проваливается. На каждую сторону одинаковое время.",
    ),
    "hanging_leg_raise": Ex(
        "Osilib oyoq ko'tarish",
        "Подъём ног в висе",
        "Silkitmasdan, tosni oldinga burib ko'taring.",
        "Без раскачки, поднимайте ноги, подкручивая таз.",
    ),
    "crunch": Ex(
        "Pressga buklanish",
        "Скручивания",
        "Bel polda, faqat kuraklarni ko'taring. Bo'yinni tortmang.",
        "Поясница на полу, поднимайте только лопатки. Не тяните шею.",
    ),
    "cable_crunch": Ex(
        "Blokda pressga buklanish",
        "Скручивания на блоке",
        "Tos qimirlamaydi, umurtqani buklab pastga harakatlaning.",
        "Таз неподвижен, двигайтесь вниз, скручивая позвоночник.",
    ),
    "russian_twist": Ex(
        "Rus burilishi",
        "Русские скручивания",
        "Oyoqlar biroz ko'tarilgan, gavdani yonma-yon buring.",
        "Ноги слегка приподняты, поворачивайте корпус из стороны в сторону.",
    ),
    "bicycle_crunch": Ex(
        "Velosiped (press)",
        "Велосипед (пресс)",
        "Qarama-qarshi tirsak va tizzani sekin yaqinlashtiring.",
        "Медленно сближайте противоположные локоть и колено.",
    ),
    # --- Conditioning --------------------------------------------------------------------
    "burpees": Ex(
        "Berpi",
        "Бёрпи",
        "Otjimaniyadan keyin sakrab turing. Yumshoq qo'nish, bir tekis temp.",
        "После отжимания выпрыгивайте вверх. Мягкое приземление, ровный темп.",
    ),
    "jumping_jacks": Ex(
        "Sakrab qo'l-oyoq yoyish",
        "Прыжки «звёздочка»",
        "Oyoq uchlarida yengil sakrang, qo'llar bosh ustida birlashadi.",
        "Прыгайте легко на носках, руки сходятся над головой.",
    ),
    "mountain_climbers": Ex(
        "Alpinist",
        "Скалолаз",
        "Planka holatida tizzalarni navbatma-navbat ko'krakka torting.",
        "В планке поочерёдно подтягивайте колени к груди.",
    ),
    "kb_swing": Ex(
        "Girya silkitish",
        "Махи гирей",
        "Harakat tosdan: dumbani qisib, girya ko'krak darajasiga chiqadi.",
        "Движение от таза: напрягите ягодицы, гиря поднимается до уровня груди.",
    ),
    "jump_squat": Ex(
        "Sakrab prisedaniya",
        "Приседания с выпрыгиванием",
        "O'tirib, portlovchi sakrang va yumshoq qo'ning.",
        "Присядьте, взрывно выпрыгните и мягко приземлитесь.",
    ),
    "thrusters": Ex(
        "Gantel bilan trasterlar",
        "Трастеры с гантелями",
        "Prisedaniyadan chiqishda gantellarni boshdan yuqoriga siqing.",
        "При выходе из приседа выжимайте гантели над головой.",
    ),
    "rowing_machine": Ex(
        "Eshkak trenajyori",
        "Гребной тренажёр",
        "Avval oyoq, keyin gavda, oxirida qo'llar. Qaytishda teskari tartibda.",
        "Сначала ноги, затем корпус, в конце руки. Возврат в обратном порядке.",
    ),
    "treadmill_intervals": Ex(
        "Yugurish yo'lakchasida intervallar",
        "Интервалы на беговой дорожке",
        "30 soniya tez yugurish / 60 soniya yurish. Pulsni kuzating.",
        "30 секунд быстрый бег / 60 секунд ходьба. Следите за пульсом.",
    ),
    "incline_walk": Ex(
        "Qiyalikda tez yurish",
        "Ходьба в гору на дорожке",
        "Qiyalik 8–12%, tezlik 5–6 km/soat. Poruchenlarni ushlamang.",
        "Наклон 8–12%, скорость 5–6 км/ч. Не держитесь за поручни.",
    ),
    "jump_rope": Ex(
        "Arqon sakrash",
        "Скакалка",
        "Bilaklar bilan aylantiring, past va tez sakrang.",
        "Вращайте кистями, прыгайте низко и часто.",
    ),
    "bike_intervals": Ex(
        "Velotrenajyorda intervallar",
        "Интервалы на велотренажёре",
        "20 soniya maksimal / 40 soniya yengil aylantirish.",
        "20 секунд максимально / 40 секунд лёгкое вращение.",
    ),
    "battle_ropes": Ex(
        "Jang arqonlari",
        "Канаты (battle ropes)",
        "Yarim o'tirgan holatda qo'llar bilan to'lqin hosil qiling.",
        "В полуприседе создавайте волны руками.",
    ),
}

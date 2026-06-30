# FarmFront — Мал Аж Ахуйн Удирдлагын Систем

Байгууллагын дотоод хэрэгцээнд зориулсан малын бүртгэл, үржил шим, Excel дата импорт болон тайлан мэдээлэл нэгтгэлийн вэб систем. Гар утсаар нэвтрэн орж үйлдэл хийж болох ч гэлээ, өөр компанитай хамтран ажиллахтай холбоотойгоор 2026.05.14-с хойш хөгжүүлэлт зогссон учраас ухаалаг утас, таблетад зориулан тусгайлан хөгжүүлээгүй.

## 🛠 Ашигласан технологиуд (Tech Stack)
 Backend / Framework: Python 3.14.+, Django 6.0.1
 Database: PostgreSQL 18.1, pgAdmin 4
 Frontend: HTML5, CSS3, JavaScript (UI/Admin backend)
 Data Import: Excel/VBA замаар малын түүхийг багцаар импортлох модуль

---

## 🚀 Локал орчинд ажиллуулах заавар (Local Setup)

Энэхүү төслийг өөрийн компьютер дээр ажиллуулахын тулд дараах алхмуудыг дарааллын дагуу хийнэ үү.

Сервер ажиллуулах: python manage.py runserver 
Localhost : http://127.0.0.1:8000/ 

Ngrok-ийн сервер (таны компьютер руу аюулгүй туннель үүсгэн сервер болгон, интернэтийн дахин давтагдашгүй түр зуурын линк үүсгэж өгнө). 
ngrok-v3-stable-windows-amd64/ngrok exe ажиллуулах
server run хийгээд ngrok exe-д ngrok http 8000 гэсэн cmd бичиж туннел үүсгэнэ. 
Public URL : https://unconducive-elinor-slavish.ngrok-free.dev/

### 1. Кодыг татаж авах (Clone Repository)
```bash
git clone [https://github.com/company/farmfront.git](https://github.com/company/farmfront.git)
cd farmfront

### 2. Виртуал орчин үүсгэж, идэвхжүүлэх (Virtual Environment)
Bash
#Windows дээр:
python -m venv venv
venv\Scripts\activate

### 3. Шаардлагатай сангуудыг суулгах (Install Dependencies)
pip install --upgrade pip
pip install -r requirements.txt

### 4. Орчны хувьсагчдыг тохируулах (.env File)
нууц үг ба түлхүүр үгс энэ file-д хадгалагдаж байгаа учраас Git рүү хийгээгүй Drive дотор хадгалж байгаа

### 5. Database Migration хийх болон Админ үүсгэх
# Баазын бүтцийг үүсгэх
python manage.py migrate

# Системд нэвтрэх админ хэрэглэгч үүсгэх
python manage.py createsuperuser

farmfront/
├── farmfront/                  # Төслийн үндсэн тохиргооны хавтас (settings.py, urls.py)
├── cow/             # Малын бүртгэл, үржлийн модуль (Models, Views)
├── static/                # CSS, JS, Зургууд
├── requirements.txt       # Суулгах шаардлагатай Python сангуудын жагсаалт
└── .gitignore             # Git-д алгасах файлуудын жагсаалт (.env, venv/)

⚠️ Анхаарах зүйлс & Арчилгаа (Production Tips)

Excel Импорт: Малын бүртгэлийг Excel-ээс багцаар импортлохдоо баганын нэршил болон дата форматыг заавал загвар (Template) файлын дагуу оруулна. Буруу формат импортын алдаа заана.

Нууцлал: Системийг сервер дээр (Production) асаах үед .env файл дахь DEBUG=False болгож өөрчлөх шаардлагатай.

Нөөцлөлт (Backup): Өгөгдлийн сангийн нөөцийг (Database backup) долоо хоног бүр автоматжуулсан скриптээр авч байхыг зөвлөж байна.
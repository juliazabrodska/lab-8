from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from abc import ABC, abstractmethod
import csv
import os

# 1. Клас об'єкта (Книга)
class Book:
    def __init__(self, id: int, title: str, author: str, year: int, image_url: str):
        self.id = id
        self.title = title
        self.author = author
        self.year = year
        self.image_url = image_url

# 2. Абстрактний клас для читання та запису
class AbstractRepository(ABC):
    @abstractmethod
    def get_all(self) -> list[Book]:
        pass

    @abstractmethod
    def get_by_id(self, item_id: int) -> Book | None:
        pass

    @abstractmethod
    def add(self, item: Book) -> None:
        pass

# 3. Реалізація роботи з CSV (Патерн Singleton)
class CsvBookRepository(AbstractRepository):
    _instance = None
    _file_path = "books.csv"

    # Патерн Singleton: гарантуємо лише один екземпляр
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(CsvBookRepository, cls).__new__(cls)
            cls._instance._initialize_csv()
        return cls._instance

    def _initialize_csv(self):
        if not os.path.exists(self._file_path):
            with open(self._file_path, mode='w', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['id', 'title', 'author', 'year', 'image_url'])

    def get_all(self) -> list[Book]:
        books = []
        with open(self._file_path, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                books.append(Book(
                    id=int(row['id']),
                    title=row['title'],
                    author=row['author'],
                    year=int(row['year']),
                    image_url=row['image_url']
                ))
        return books

    def get_by_id(self, item_id: int) -> Book | None:
        books = self.get_all()
        for b in books:
            if b.id == item_id:
                return b
        return None

    def add(self, book: Book) -> None:
        books = self.get_all()
        # Генеруємо новий ID
        new_id = max([b.id for b in books] + [0]) + 1
        book.id = new_id
        
        with open(self._file_path, mode='a', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([book.id, book.title, book.author, book.year, book.image_url])

# Ініціалізація FastAPI та Jinja2
app = FastAPI(title="Library App")
templates = Jinja2Templates(directory="templates")
repo = CsvBookRepository()

# 4. Сторінка "список"
@app.get("/books", response_class=HTMLResponse)
async def list_books(request: Request):
    books = repo.get_all()
    # ВИПРАВЛЕНО: Додано request=request, name=..., context=...
    return templates.TemplateResponse(
        request=request, 
        name="list.html", 
        context={"request": request, "books": books}
    )

# 5. Сторінка "один об'єкт"
@app.get("/books/{book_id}", response_class=HTMLResponse)
async def book_detail(request: Request, book_id: int):
    book = repo.get_by_id(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    # ВИПРАВЛЕНО: Додано request=request, name=..., context=...
    return templates.TemplateResponse(
        request=request, 
        name="detail.html", 
        context={"request": request, "book": book}
    )

# 6. Сторінка "новий об'єкт" (Форма)
@app.get("/new", response_class=HTMLResponse)
async def new_book_form(request: Request):
    # ВИПРАВЛЕНО: Додано request=request, name=..., context=...
    return templates.TemplateResponse(
        request=request, 
        name="form.html", 
        context={"request": request}
    )

# Обробка POST-запиту з форми
@app.post("/new", response_class=HTMLResponse)
async def create_book(
    request: Request,
    title: str = Form(...),
    author: str = Form(...),
    year: int = Form(...),
    image_url: str = Form(...)
):
    new_book = Book(id=0, title=title, author=author, year=year, image_url=image_url)
    repo.add(new_book)
    # Після створення перенаправляємо на список
    return RedirectResponse(url="/books", status_code=303)

# Кореневий маршрут перенаправляє на список
@app.get("/")
async def root():
    return RedirectResponse(url="/books")
'''
https://flask.palletsprojects.com/en/stable/config/
Sobre arquivos de configuração.
'''
import os


def main() -> None:
    create_app_file()
    create_directories()
    create_style_css()
    create_templates()
    create_blueprint_notas()
    create_database_manager()
    return None



def create_app_file(filename : str = 'app.py') -> None:
    with open(filename, mode="w", encoding='utf-8') as f:
        f.write(
f"""from flask import Blueprint, current_app, Flask, flash, g, redirect, render_template, request, url_for
from flask_wtf.csrf import CSRFProtect
import sqlite3

from bp_notas.routes import notas  
from DBManager import DBManager

app = Flask(__name__.split('.')[0])
app.secret_key = 'Minha Super Chave Secreta'
csrf = CSRFProtect(app)
app.register_blueprint(notas, url_prefix='/notas')


###########################################################
# Banco de dados

def _get_flask_g_conn() -> sqlite3.Connection | None:
    '''Obtém a conexão do objeto g do Flask, caso exista.'''
    return g.get("_sqlite_conn")

def _set_flask_g_conn(conn: sqlite3.Connection | None) -> None:
    '''Armazena uma conexão no objeto g do Flask.'''
    if conn is None:
        g.pop("_sqlite_conn", None)
    else:
        g._sqlite_conn = conn


def init_db(app: Flask, db_path: str = "users.db") -> None:
    db_manager = DBManager(get_injected_conn=_get_flask_g_conn, 
                           set_injected_conn=_set_flask_g_conn,
                           db_path=db_path)
    app.extensions["db_manager"] = db_manager

    '''@app.teardown_appcontext - Chama a função close_db na aplicação após cada request
    para remover a conexão do banco do objeto g.'''
    @app.teardown_appcontext
    def close_db(_exception: BaseException | None = None) -> None:
        db_manager.close_injected_connection()


# Função para obter o DBManager dentro do contexto da requisição
def get_db() -> DBManager:
    return current_app.extensions["db_manager"]


# Banco FIM
############################################################


init_db(app, "users.db")








@app.route("/", methods=['GET'])
@app.route("/<name>/", methods=['GET', 'POST'])
def index(name = None):
    return render_template("index.html", name=name) 

    
@app.route("/teste/<name>/", methods=['GET', 'POST'])
def teste(name):
    if request.method == 'POST':
        return "POSTEI"
    db = get_db()
    teste = db.get_connection().execute(
        "SELECT username FROM users WHERE id = ?", (1,),).fetchone()
    print(teste["username"])
    users = db.find_users()

    return render_template("index.html", name=teste["username"])


@app.route("/user/", methods=['GET', 'POST'])
def user():
    if request.method =='POST':
        username = request.form.get('username')
        password = request.form.get('password')

        db = get_db()
        ok, mensagem = db.add_user(username, password)
        if not ok:
            flash(mensagem, "danger")
            return redirect(url_for('user'))
        
        flash(mensagem, "success")
        return redirect(url_for('user'))
    db=get_db()
    users = db.find_users()
    return render_template('users.html', users=users)


@app.route("/user/edit/<int:id>", methods=['GET', 'POST'])
def edit_user(id):
    if request.method == 'POST':
        db = get_db()
        username = request.form.get('username')
        password = request.form.get('password')
        ok, mensagem = db.edit_user(username, password, id)
        if not ok:
            flash(mensagem, 'danger')
            return redirect(url_for('user'))
        flash(mensagem, 'success')
        db = get_db()
        return redirect(url_for('user'))
    db = get_db()
    user_to_edit = db.find_user_by_id(id)
    users = db.find_users()
    return render_template('users.html', users=users, user_to_edit=user_to_edit)




@app.route("/user/delete/<int:id>", methods=['GET'])
def delete_user(id):
    db = get_db()
    ok, mensagem = db.delete_user(id)
    if not ok:
        flash(mensagem, 'danger')
        return redirect(url_for('user'))
    flash(mensagem, 'success')
    return redirect(url_for('user'))

    

@app.route("/books/", methods=['GET', 'POST'])
def books():
    if request.method == 'POST':
        titulo = request.form.get('titulo')
        autor = request.form.get('autor')
        ano = request.form.get('ano')
        
        db = get_db()
        db.add_book(titulo, autor, ano)
        flash(f"Livro: {{ titulo }} - {{ autor}} - {{ ano }} incluído com sucesso!", 'success')
        return redirect(url_for('books'))
    db = get_db()
    books = db.find_books()
    return render_template('books.html', books=books)

    
@app.route("/books/edit/<int:id>", methods=['GET', 'POST'])
def edit_book(id):
    if request.method == 'POST':
        db = get_db()
        titulo = request.form.get('titulo')
        autor = request.form.get('autor')
        ano = request.form.get('ano')
        if ano != None:
            ano = int(ano)
        else:
            ano = 0
        db.edit_book(titulo, autor, ano, id)
        flash(f"Livro {{ titulo }} editado com sucesso!", 'success')
        return redirect(url_for('books'))
    db = get_db()
    book_to_edit = db.find_book_by_id(id)
    books = db.find_books()
    return render_template('books.html', books=books, book_to_edit=book_to_edit)

    
    
@app.route("/books/delete/<int:id>", methods=['GET'])
def delete_book(id):
    db = get_db()
    db.delete_book(id)
    flash(f"Livro com id={{ id }} deletado com sucesso!", 'success')
    return redirect(url_for('books'))


@app.route('/logo')
def logo():
    '''Fornece arquivos estáticos diretamente.'''
    return current_app.send_static_file('img/notas.png')

    
if __name__ == "__main__":
    app.run(debug=True)

""")
    print("app.py criado com sucesso.")
    return None



def create_blueprint_notas() -> None:
    with open('bp_notas/routes.py', "w", encoding="utf-8") as f:
        f.write(
"""
from flask import Blueprint, render_template

notas = Blueprint('notas', __name__, template_folder='templates')

@notas.route('/')  
def index():  
    return render_template('bp_notas/notas.html')
""")
    print("bp_notas/routes.py criado com sucesso.")
        
    with open("bp_notas/__init__.py", "w", encoding="utf-8") as f:
        print("bp_notas/__init__.py criado com sucesso.")
    return None


def create_directories() -> None:
    directories = ['templates', 'static/css', 'static/js', 'static/img', 'bp_notas/templates/bp_notas']
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"{ directory } criado com sucesso. ")
    return None


def create_style_css() -> None:
    with open("static/css/style.css", "w", encoding="utf-8") as f:
        f.write(
"""
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
    line-height: 1.5;
}
"""
       )
    return None


def create_templates() -> None:
    create_template_base()
    create_template_index()
    create_template_books()
    create_template_users()
    create_template_notas()
    return None


def create_template_base() -> None:
    with open('templates/base.html', "w", encoding="utf-8") as f:
        f.write(
"""<!doctype html>
<html lang="pt-br">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{% block title %}{% endblock %}</title>

    <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined" rel="stylesheet" />

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/dist/css/bootstrap.min.css" rel="stylesheet" integrity="sha384-sRIl4kxILFvY47J16cr9ZwB07vP4J8+LH7qKQnuqkuIAvNWLzeN8tE5YBujZqJLB" crossorigin="anonymous">
    <link rel="stylesheet" href="{{ url_for('static', filename='css/style.css') }}">
  </head>
  <body>
        <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/dist/js/bootstrap.bundle.min.js" integrity="sha384-FKyoEForCGlyvwx9Hj09JcYn3nv7wiPVlz7YYwJrWVcXK/BmnVDxM+D2scQbITxI" crossorigin="anonymous"></script>
        <div class="container">

           <nav class="navbar navbar-expand-lg bg-dark" data-bs-theme="dark">
                <div class="container-fluid">
                    <a class="navbar-brand" href="#">Navbar scroll</a>
                    <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarScroll" aria-controls="navbarScroll" aria-expanded="false" aria-label="Toggle navigation">
                    <span class="navbar-toggler-icon"></span>
                    </button>
                    <div class="collapse navbar-collapse" id="navbarScroll">
                    <ul class="navbar-nav me-auto my-2 my-lg-0 navbar-nav-scroll" style="--bs-scroll-height: 100px;">
                        <li class="nav-item">
                            <a class="nav-link active" aria-current="page" href="{{ url_for('index') }}">Home</a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link" href="{{ url_for('index', name='nagas') }}">Home Name</a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link" href="{{ url_for('notas.index') }}">Notas Blueprint</a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link" href="{{ url_for('user') }}">Usuários</a>
                        </li>
                        <li class="nav-item dropdown">
                            <a class="nav-link dropdown-toggle" href="#" role="button" data-bs-toggle="dropdown" aria-expanded="false">
                                Livros
                            </a>
                        <ul class="dropdown-menu">
                            <li><a class="dropdown-item" href="{{ url_for('books') }}">Todos os livros</a></li>
                            <li><a class="dropdown-item" href="#">Another action</a></li>
                            <li><hr class="dropdown-divider"></li>
                            <li><a class="dropdown-item" href="#">Something else here</a></li>
                        </ul>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link disabled" aria-disabled="true">Link</a>
                        </li>
                    </ul>
                    <form class="d-flex" role="search">
                        <input class="form-control me-2" type="search" placeholder="Search" aria-label="Search"/>
                        <button class="btn btn-outline-success" type="submit">Search</button>
                    </form>
                    </div>
                </div>
            </nav>
            
            {% block body %}
            {% endblock %}
        </div>
  </body>
</html>
""")
    print("templates/base.html criado com sucesso.")
    return None


def create_template_index() -> None:
    with open('templates/index.html', "w", encoding="utf-8") as f:
        f.write(
"""{% extends "base.html" %}
{% block title %}Index{% endblock %}
{% block body %}
    <h1>Index</h1>
    {% if name %}
        <p>Hello, {{ name }}!</p>
    {% else %}
        <p>Hello, World!</p>
    {% endif %}
    <hr>

    <p>Exemplo de imagem servida da pasta 'static':</p>
    <img src="{{ url_for('static', filename='img/notas.png') }}" alt="Imagem de exemplo" style="max-width: 100px;">

    <hr>
    
    <p>
        Link direto para um arquivo da pasta 'static/img':
        <a href=" {{ url_for('logo') }}">logo.png</a>.
    </p>
        
{% endblock %}
""")
    print("templates/base.html criado com sucesso.")
    return None


def create_template_books() -> None:
    with open('templates/books.html', 'w', encoding='utf-8') as f:
        f.write(
"""{% extends "base.html" %}
{% block title %}Books{% endblock %}
{% block body %}


    <script src="https://ajax.googleapis.com/ajax/libs/jquery/3.7.1/jquery.min.js"></script>
    <h1>Books</h1>

    {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
        {% for category, message in messages %}
            <div class="alert alert-{{ category }}">{{ message }}</div>
        {% endfor %}
        {% endif %}
    {% endwith %}

    <hr>

    <form method="POST" action="{{ url_for('edit_book', id=book_to_edit.id ) if book_to_edit else '/books/' }}">

        <input type="hidden" name="csrf_token" value="{{ csrf_token() }}"/>

        {% if book_to_edit %}
            <input type="hidden" value="{{ book_to_edit.id if book_to_edit else '' }}">
        {% endif %}

        <div class="mb-3">
            <label for="titulo" class="form-label">Título</label>
            <input type="text" class="form-control" id="titulo" name='titulo' placeholder="Título" value="{{ book_to_edit.titulo if book_to_edit else '' }}" required>
        </div>
        <div class="mb-3">
            <label for="autor" class="form-label">Autor</label>
            <input type="text" class="form-control" id="autor" name='autor' placeholder="Autor" value="{{ book_to_edit.autor if book_to_edit else '' }}" required>
        </div>
        <div class="mb-3">
            <label for="ano" class="form-label">Ano</label>
            <input type="text" class="form-control" id="ano" name='ano' placeholder="Ano" value="{{ book_to_edit.ano if book_to_edit else '' }}" required>
        </div>
        
        <button type="submit" class="btn btn-primary">{{ 'Update' if book_to_edit else 'Submit' }}</button>
    </form>

    <hr>
    <input class="form-control" id="myInput" type="text" placeholder="Search..">
    <table class="table table-striped table-hover table-bordered">
        <thead class="table-dark">
            <tr>
                <th>Título</th>
                <th>Autor</th>
                <th>Ano</th>
                <th>Editar</th>
                <th>Excluir</th>
            </tr>
        </thead>
        <tbody id="myTable">
            {% for book in books %}
            <tr>
                <td> {{ book.titulo }} </td>
                <td> {{ book.autor }} </td>
                <td> {{ book.ano }} </td>
                <td>
                    <a href="{{ url_for('books') }}edit/{{ book.id }}">
                        <span class="material-symbols-outlined">
                            edit
                        </span>
                    </a>
                </td>
                <td>
                    <a href="{{ url_for('books') }}delete/{{ book.id }}">
                        <span class="material-symbols-outlined">
                            delete
                        </span>
                    </a>
                </td>
            </tr>
        {% endfor %}
        </tbody>
    </table>

    <script>
        $(document).ready(function(){
        $("#myInput").on("keyup", function() {
            var value = $(this).val().toLowerCase();
            $("#myTable tr").filter(function() {
            $(this).toggle($(this).text().toLowerCase().indexOf(value) > -1)
            });
        });
        });
    </script>
{% endblock %}
""")
    print("templates/books.html criado com sucesso.")
    return None


def create_template_users() -> None:
    with open('templates/users.html', 'w', encoding='utf-8') as f:
        f.write(
"""{% extends "base.html" %}
{% block title %}Usuários{% endblock %}
{% block body %}


    <script src="https://ajax.googleapis.com/ajax/libs/jquery/3.7.1/jquery.min.js"></script>
    <h1>Usuários</h1>

    {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
        {% for category, message in messages %}
            <div class="alert alert-{{ category }}">{{ message }}</div>
        {% endfor %}
        {% endif %}
    {% endwith %}

    <hr>

    <form method="POST" action="{{ url_for('edit_user', id=user_to_edit.id ) if user_to_edit else '/user/' }}">

        <input type="hidden" name="csrf_token" value="{{ csrf_token() }}"/>
        
        {% if user_to_edit %}
            <input type="hidden" value="{{ user_to_edit.id if user_to_edit else '' }}">
        {% endif %}

        <div class="mb-3">
            <label for="username" class="form-label">Username:</label>
            <input type="text" class="form-control" id="username" name='username' value="{{ user_to_edit.username if user_to_edit else '' }}" required>
        </div>
        <div class="mb-3">
            <label for="password" class="form-label">Senha:</label>
            <input type="text" class="form-control" id="password" name='password' required>
        </div>
        
        <button type="submit" class="btn btn-primary">{{ 'Update' if user_to_edit else 'Submit' }}</button>
    </form>


    <hr>
    <input class="form-control" id="myInput" type="text" placeholder="Search..">
    <table class="table table-striped table-hover table-bordered">
        <thead class="table-dark">
            <tr>
                <th>id</th>
                <th>Nome</th>
                <th>hash</th>
                <th>Editar</th>
                <th>Excluir</th>
            </tr>
        </thead>
        <tbody id="myTable">
            {% for user in users %}
            <tr>
                <td> {{ user.id }} </td>
                <td> {{ user.username }} </td>
                <td> {{ user.password }} </td>
                <td>
                    <a href="{{ url_for('user') }}edit/{{ user.id }}">
                        <span class="material-symbols-outlined">
                            edit
                        </span>
                    </a>
                </td>
                <td>
                    <a href="{{ url_for('user') }}delete/{{ user.id }}">
                        <span class="material-symbols-outlined">
                            delete
                        </span>
                    </a>
                </td>
            </tr>
        {% endfor %}
        </tbody>
    </table>

    <script>
        $(document).ready(function(){
        $("#myInput").on("keyup", function() {
            var value = $(this).val().toLowerCase();
            $("#myTable tr").filter(function() {
            $(this).toggle($(this).text().toLowerCase().indexOf(value) > -1)
            });
        });
        });
    </script>
{% endblock %}
"""
    )
    print("templates/users.html criado com sucesso.")
    return None


def create_template_notas() -> None:
    with open('bp_notas/templates/bp_notas/notas.html', "w", encoding="utf-8") as f:
        f.write(
"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <title>Notas</title>
</head>
<body>
    <a href=" {{ url_for('index') }} ">Index</a> | 
    <a href=" {{ url_for('index', name='nagas') }}">Index name</a> |
    <a href=" {{ url_for('logo') }}">Logo</a> |
    <a href=" {{ url_for('notas.index') }}">Notas</a>
    
    <h1>Notas Blueprint</h1>
    <hr>

    <img src="{{ url_for('static', filename='img/notas.png') }}" alt="Imagem de exemplo" style="max-width: 400px;">
</body>
</html>
""")
    print("bp_notas/templates/notas/notas.html criado com sucesso.")
    return None



def create_database_manager() -> None:
    with open('DBManager.py', "w", encoding='utf-8') as f:
        f.write(
"""import sqlite3
from contextlib import contextmanager
from typing import Callable, Generator
from contextlib import closing
from werkzeug.security import generate_password_hash

''' https://typing.python.org/en/latest/spec/callables.html#callable
The Callable special form can be used to specify the signature of a 
function within a type expression. 
The syntax is Callable[[Param1Type, Param2Type], ReturnType]'''
ConnectionGetter = Callable[[], sqlite3.Connection | None]
ConnectionSetter = Callable[[sqlite3.Connection | None], None]


class DBManager:
    def __init__(self, 
                 get_injected_conn : ConnectionGetter, 
                 set_injected_conn : ConnectionSetter , 
                 db_path: str = "users.db"):
        '''Injeta as funções que fornecem as conexões.'''
        self.db_path: str = db_path
        self._get_injected_conn = get_injected_conn
        self._set_injected_conn = set_injected_conn


    def get_connection(self) -> sqlite3.Connection:
        '''Reutiliza a conexção de injetada ou caso não exista abre uma nova.'''
        conn = self._get_injected_conn()
        if conn is None:
            conn = self.create_connection()
            self._set_injected_conn(conn)
            print("Nova conexão criada.")
        else:
            print("Conexão reutilizada.")
        return conn


    def create_connection(self) -> sqlite3.Connection:
        '''Cria uma nova conexão com suporte a Row factory.'''
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn
    

    @contextmanager
    def transaction(self) -> Generator[sqlite3.Cursor, None, None]:
        '''Inicia uma tansação no banco de dados e permite que a aplicação
          possa reusar a mesma conexão injetada com commit/rollback automáticos.'''
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            yield cursor
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()


    def close_injected_connection(self) -> None:
        '''Fecha a conexão e seta a conexão injetada para None.'''
        conn = self._get_injected_conn()
        if conn is not None:
            conn.close()
            self._set_injected_conn(None)
            print("Conexão encerrada.")
    

    def create_table_user(self) -> None:
        '''Cria a tabela user.
        - É necessário usar dois comandos "with" aninhados.
        - O primeiro "with closing" fecha automaticamente a conexão com o banco de dados
        após o uso.
        - O segundo with conn gerencia a transação e realiza o commit/rollback automaticamente.
        '''
        try:
            with closing(self._get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        '''
                        CREATE TABLE IF NOT EXISTS users (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            username TEXT UNIQUE NOT NULL,
                            password TEXT NOT NULL
                        );
                        '''
                    )
        except sqlite3.Error as e:
            print(f"Erro ao criar tabela: {e}")
        return None

    
    def add_test_user(self) -> None:
        try:
            with closing(self._get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    hashed_password = generate_password_hash("senha123", method="pbkdf2:sha256")
                    cursor.execute(
                        "INSERT INTO users (username, password) VALUES (?, ?)",
                        ("teste_user", hashed_password)
                    )
                    print("Usuário de teste adicionado com sucesso.")
        except sqlite3.IntegrityError:
            print("Usuário de teste já existe.")
        except sqlite3.Error as e:
            print(f"Erro ao adicionar usuário: {e}")
        return None
    
        
    def add_user(self, username : str | None, password : str | None) -> bool:
        try:
            with closing(self._get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    hashed_password = generate_password_hash(password, method="pbkdf2:sha256")
                    cursor.execute(
                        '''INSERT INTO users (username, password) 
                        VALUES (?, ?)''', (username, hashed_password)
                    )
                    conn.commit()
                    return True, f"Usuário { username } cadastrado com sucesso!"
        except sqlite3.Error as e:
            return(False, f"Erro: { e }")
        return None
        
    
    def edit_user(self, username : str | None, password : str | None, id : str | None) -> bool:
        try:
            with closing(self._get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    hashed_password = generate_password_hash(password, method="pbkdf2:sha256")
                    cursor.execute(
                        '''
                        UPDATE users SET username=?, password=? WHERE id = ? 
                        ''', (username, hashed_password, id)
                    )
                    conn.commit()
                    return True, f"Usuário { username } editado com sucesso!"
        except sqlite3.Error as e:
            return(False, f"Erro: { e }")
        return None
    
    
    def delete_user(self, id : str | None) -> None:
        try:
            with closing(self._get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        '''
                        DELETE FROM users WHERE id = ? 
                        ''', (id,)
                    )
                    conn.commit()
                    return True, f"Usuário com id { id } deletado com sucesso!"
        except sqlite3.Error as e:
            return(False, f"Erro: { e }")
        return None
        

    def find_users(self) -> list[sqlite3.Row]:
        user_data: list[sqlite3.Row] = []
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users")
            user_data = cursor.fetchall()
        except sqlite3.Error as e:
            print(f"Erro ao buscar por username: {e}")
        return user_data
    
        
    def find_user_by_username(self, username: str) -> sqlite3.Row | None:
        user_data: sqlite3.Row | None = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
            user_data = cursor.fetchone()
        except sqlite3.Error as e:
            print(f"Erro ao buscar por username: {e}")
        return user_data

    
    def find_user_by_id(self, user_id: str) -> sqlite3.Row | None:
        user_data: sqlite3.Row | None = None
        try:
            with closing(self._get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
                user_data = cursor.fetchone()
        except sqlite3.Error as e:
            print(f"Erro ao buscar por ID: {e}")
        return user_data



 
    def create_table_books(self) -> None:
        try:
            with closing(self._get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    cursor.execute('DROP TABLE books')
                    cursor.execute(
                        '''
                        CREATE TABLE IF NOT EXISTS books (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            titulo TEXT NOT NULL,
                            autor TEXT NOT NULL,
                            ano INT NOT NULL
                        );
                        '''
                    )
        except sqlite3.Error as e:
            print(f"Erro ao criar tabela { e }")
        return None
    

    def add_test_books(self) -> None:
        try:
            with closing(self._get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    data = [('O Senhor dos Anéis', 'J.R.R.Tolkien', 1956),
                            ('O Pequeno Príncipe', 'Antoine de Saint\\'Exupery', 1945),
                            ('A Bota do Bode', 'Editora Atica', 1994),
                            ('Eye In The Sky', 'Phillip K. Dickens', 1962),
                            
                            ]
                    cursor.executemany(
                        '''INSERT INTO books (titulo, autor, ano) 
                        VALUES (?, ?, ?)''', data
                    )
        except sqlite3.Error as e:
            print(f"Erro: { e }")
        return None


    def add_book(self, titulo : str | None, autor : str | None, ano : str | None) -> None:
        try:
            with closing(self._get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        '''INSERT INTO books (titulo, autor, ano) 
                        VALUES (?, ?, ?)''', (titulo, autor, ano)
                    )
        except sqlite3.Error as e:
            print(f"Erro: { e }")
        return None
    
        
    def edit_book(self, titulo : str | None, autor : str | None, ano : int, id : str | None) -> None:
        try:
            with closing(self._get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        '''
                        UPDATE books SET titulo=?, autor=?, ano=? WHERE id = ? 
                        ''', (titulo, autor, ano, id)
                    )
        except sqlite3.Error as e:
            print(f"Erro: { e }")
        return None

    
    def delete_book(self, id : str | None) -> None:
        try:
            with closing(self._get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        '''
                        DELETE FROM books WHERE id = ? 
                        ''', (id,)
                    )
        except sqlite3.Error as e:
            print(f"Erro: { e }")
        return None


    def find_books(self) -> list[sqlite3.Row]:
        books_data: list[sqlite3.Row] = []
        try:
            with closing(self._get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    cursor.execute('SELECT * FROM books')
                    books_data = cursor.fetchall()
        except sqlite3.Error as e:
            print(f'Erro ao buscar por username: {e}')
        return books_data

        
    def find_book_by_id(self, id : int) -> sqlite3.Row | None:
        book_data: sqlite3.Row | None = None
        try:
            with closing(self._get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    cursor.execute('SELECT id, titulo, autor, ano FROM books WHERE id = ?', (id,))
                    book_data = cursor.fetchone()
        except sqlite3.Error as e:
            print(f'Erro ao buscar por id: {e}')
        return book_data

if __name__ == '__main__':
    db = DBManager()
    db._get_connection()

    db.create_table_user()
    db.create_table_books()
    
    db.add_test_user()
    db.add_test_books()
"""
)
    print("DBManager.py criado com sucesso.")
    return None


if __name__ == "__main__":
    main()
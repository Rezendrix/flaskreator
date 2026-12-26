'''
https://flask.palletsprojects.com/en/stable/config/
Sobre arquivos de configuração.
'''
import os
from flaskreator_db import create_database_manager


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
"""from flask import Blueprint, current_app, Flask, flash, g, redirect, render_template, request, url_for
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


@app.route("/cfgdb/")
def cfgdb():
    db = get_db()

    db.create_table_usuarios()
    db.create_table_books()
    db.create_table_autores()
    db.create_table_book_autores()
    
    db.add_test_users()
    db.add_test_autors()
    db.add_test_books()
    db.add_test_book_autores()

    print('cheguei até aqui.')
    return redirect(url_for('index'))




@app.route("/", methods=['GET'])
@app.route("/<name>/", methods=['GET', 'POST'])
def index(name = None):
    return render_template("index.html", name=name) 

    
@app.route("/teste/<int:id>/", methods=['GET', 'POST'])
def teste(id):
    if request.method == 'POST':
        return "POSTEI"
    db = get_db()
    teste = db.get_connection().execute(
        "SELECT username FROM users WHERE id = ?", (id,),).fetchone()
    print(teste["username"])
    usuario = db.find_user_by_id(id)
    return render_template("index.html", name=teste["username"], usuario=usuario)


@app.route("/user/", methods=['GET', 'POST'])
def user():
    if request.method =='POST':
        nome_completo = request.form.get('nome_completo')
        username = request.form.get('username')
        email = request.form.get('email')
        perfil = request.form.get('perfil')
        password = request.form.get('password')

        db = get_db()
        ok, mensagem = db.add_user(nome_completo, username, email, perfil, password)
        if not ok:
            flash(mensagem, "danger")
            return redirect(url_for('user'))
        
        flash(mensagem, "success")
        return redirect(url_for('user'))
    db=get_db()
    users = db.find_usuarios()
    return render_template('users.html', users=users)

    
@app.route("/user/pesquisa", methods=['GET', 'POST'])
def user_pesquisa():
    nome_completo = (request.args.get('nome_completo') or '').strip()
    username = (request.args.get('username') or '').strip()
    email = (request.args.get('email') or '').strip()
    perfil = (request.args.get('perfil') or '').strip()
    id = (request.args.get('id') or '').strip()

    sql = "SELECT id, nome_completo, username, email, perfil FROM usuarios"
    condicoes = []
    parametros = []

    if nome_completo:
        nome_completo_escapado = nome_completo.replace("\\\\", "\\\\\\\\").replace("%", "\\\\%").replace("_", "\\\\_")
        condicoes.append("nome_completo LIKE ? ESCAPE '\\\\'")
        parametros.append(f"%{ nome_completo_escapado }%")

    if username:
        username_escapado = username.replace("\\\\", "\\\\\\\\").replace("%", "\\\\%").replace("_", "\\\\_")
        condicoes.append("username LIKE ? ESCAPE '\\\\'")
        parametros.append(f"%{ username_escapado }%")

    if id:
        try:
            parametros.append(int(id))
            condicoes.append("id = ?")
        except ValueError as e:
            flash(f"ID inválido. Erro: {e} ", "danger")
            pass
        

    if condicoes:
        sql += " WHERE " + " AND ".join(condicoes)

    sql += " ORDER BY id ASC"

    #print(sql)

    db = get_db()
    resultados = db.get_connection().execute(sql, parametros).fetchall()


    filtros = {
        'nome_completo' : nome_completo,
        'username' : username,
        'id' : id,
        'email' : email,
        'perfil' : perfil
    }
    return render_template('users_pesquisa.html', resultados=resultados, filtros=filtros)


@app.route("/user/edit/<int:id>", methods=['GET', 'POST'])
def edit_user(id):
    if request.method == 'POST':
        db = get_db()
        nome_completo = request.form.get('nome_completo')
        username = request.form.get('username')
        email = request.form.get('email')
        perfil = request.form.get('perfil')
        password = request.form.get('password')

        ok, mensagem = db.edit_user(nome_completo, username, email, perfil, password, id)
        if not ok:
            flash(mensagem, 'danger')
            return redirect(url_for('user'))
        flash(mensagem, 'success')
        db = get_db()
        return redirect(url_for('user'))
    db = get_db()
    user_to_edit = db.find_user_by_id(id)
    users = db.find_usuarios()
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
        edicao = request.form.get('edicao')
        editora = request.form.get('editora')
        ano = request.form.get('ano')
        
        db = get_db()
        status, mensagem = db.add_book(titulo, autor, edicao, editora, ano)
        if status:
            flash(f"{status} - {mensagem}", 'success')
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
        edicao = request.form.get('edicao')
        editora = request.form.get('editora')
        ano = request.form.get('ano')
        if ano != None:
            ano = int(ano)
        else:
            ano = 0
        db.edit_book(titulo, autor, edicao, editora, ano, id)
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
    create_template_users_pesquisa()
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
                            <a class="nav-link" href="{{ url_for('cfgdb') }}">Config Database</a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link" href="{{ url_for('notas.index') }}">Notas Blueprint</a>
                        </li>
                        <li class="nav-item dropdown">
                            <a class="nav-link dropdown-toggle" href="#" role="button" data-bs-toggle="dropdown" aria-expanded="false">
                                Usuários
                            </a>
                            <ul class="dropdown-menu">
                                <li><a class="dropdown-item" href="{{ url_for('user') }}">Cadastrar Usuário</a></li>
                                <li><a class="dropdown-item" href="{{ url_for('teste', id=1) }}">Teste Usuário</a></li>
                                <li><a class="dropdown-item" href="{{ url_for('user_pesquisa') }}">Pesquisar Usuário</a></li>
                                <li><hr class="dropdown-divider"></li>
                                <li><a class="dropdown-item" href="#">Something else here</a></li>
                            </ul>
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

    {% if usuario %}
        <p>O usuário é {{ usuario.username }} #{{ usuario.id }}</p>
    {% endif %}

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
            <label for="edicao" class="form-label">Edição</label>
            <input type="number" class="form-control" id="edicao" name='edicao' placeholder="edicao" value="{{ book_to_edit.edicao if book_to_edit else '' }}" required>
        </div>
        <div class="mb-3">
            <label for="editora" class="form-label">Editora</label>
            <input type="text" class="form-control" id="editora" name='editora' placeholder="editora" value="{{ book_to_edit.editora if book_to_edit else '' }}" required>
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
                <th>Edição</th>
                <th>Editora</th>
                <th>Editar</th>
                <th>Excluir</th>
            </tr>
        </thead>
        <tbody id="myTable">
            {% for book in books %}
            <tr>
                <td> {{ book.titulo }} </td>
                <td> {{ book.nome }} </td>
                <td> {{ book.edicao }} </td>
                <td> {{ book.editora }} </td>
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
            <label for="nome_completo" class="form-label">Nome completo:</label>
            <input type="text" class="form-control" id="nome_completo" name='nome_completo' value="{{ user_to_edit.nome_completo if user_to_edit else '' }}">
        </div>
        <div class="mb-3">
            <label for="username" class="form-label">Username:</label>
            <input type="text" class="form-control" id="username" name='username' value="{{ user_to_edit.username if user_to_edit else '' }}" required>
        </div>
        <div class="mb-3">
            <label for="email" class="form-label">E-mail:</label>
            <input type="text" class="form-control" id="email" name='email' value="{{ user_to_edit.email if user_to_edit else '' }}" required>
        </div>
        <div class="mb-3">
            <label for="perfil" class="form-label">Perfil:</label>
            <select class="form-select form-select-lg mb-3" id="perfil" name="perfil" aria-label="Large select example" required>
                <option value="">Selecione...</option> 
                <option>Usuário</option> 
                <option>Bibliotecário</option> 
            </select>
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
                <th>Nome de usuário</th>
                <th>Perfil</th>
                <th>Email</th>
                <th>Editar</th>
                <th>Excluir</th>
            </tr>
        </thead>
        <tbody id="myTable">
            {% for user in users %}
            <tr>
                <td> {{ user.id }} </td>
                <td> {{ user.nome_completo }} </td>
                <td> {{ user.username }} </td>
                <td> {{ user.perfil }} </td>
                <td> {{ user.email }} </td>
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


def create_template_users_pesquisa() -> None:
    with open('templates/users_pesquisa.html', "w", encoding="utf-8") as f:
        f.write(
"""{% extends "base.html" %}
{% block title %}Usuários - Pesquisar{% endblock %}
{% block body %}


    <script src="https://ajax.googleapis.com/ajax/libs/jquery/3.7.1/jquery.min.js"></script>
    <h1>Usuários - Pesquisar</h1>

    {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
        {% for category, message in messages %}
            <div class="alert alert-{{ category }}">{{ message }}</div>
        {% endfor %}
        {% endif %}
    {% endwith %}

    <hr>

    <form method="GET" action="{{ url_for('user_pesquisa') }}">

        <input type="hidden" name="csrf_token" value="{{ csrf_token() }}"/>
        <div class="mb-3">
            <label for="nome_completo" class="form-label">Nome completo:</label>
            <input type="text" class="form-control" id="nome_completo" name='nome_completo' value="{{ filtros.nome_completo or '' }}">
        </div>
        <div class="mb-3">
            <label for="username" class="form-label">Username:</label>
            <input type="text" class="form-control" id="username" name='username' value="{{ filtros.username or '' }}">
        </div>
        <div class="mb-3">
            <label for="id" class="form-label">id:</label>
            <input type="text" class="form-control" id="id" name='id' value="{{ filtros.id or '' }}">
        </div>
        <div class="mb-3">
            <label for="email" class="form-label">email:</label>
            <input type="text" class="form-control" id="email" name='email' value="{{ filtros.email or '' }}">
        </div>
        <div class="mb-3">
            <label for="perfil" class="form-label">Perfil:</label>
            <select class="form-select form-select-lg mb-3" aria-label="Large select example" required>
                <option value="">Selecione...</option> 
                <option>Usuário</option> 
                <option>Bibliotecário</option> 
            </select>
        </div>
        
        <button type="submit" class="btn btn-primary">Pesquisar</button>
    </form>


    <hr>
    <input class="form-control" id="myInput" type="text" placeholder="Search..">
    <table class="table table-striped table-hover table-bordered">
        <thead class="table-dark">
            <tr>
                <th>id</th>
                <th>Nome</th>
                <th>Username</th>
                <th>E-mail</th>
                <th>Perfil</th>
                <th>Editar</th>
                <th>Excluir</th>
            </tr>
        </thead>
        <tbody id="myTable">
            {% for user in resultados %}
            <tr>
                <td> {{ user.id }} </td>
                <td> {{ user.nome_completo }} </td>
                <td> {{ user.username }} </td>
                <td> {{ user.email }} </td>
                <td> {{ user.perfil }} </td>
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
""")
    print("templates/users_pesquisa.html criado com sucesso.")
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






if __name__ == "__main__":
    main()
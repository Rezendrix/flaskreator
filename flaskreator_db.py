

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
                 db_path: str = "usuarios.db"):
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
    

    def create_table_usuarios(self) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('DROP TABLE IF EXISTS usuarios')
            cursor.execute(
                '''
                CREATE TABLE IF NOT EXISTS usuarios (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome_completo   TEXT NOT NULL,
                    username        TEXT UNIQUE NOT NULL,
                    email           TEXT NOT NULL UNIQUE,
                    perfil          TEXT NOT NULL DEFAULT 'usuario' CHECK (perfil IN ('Usuário', 'Bibliotecário')),
                    fl_bloqueado    INTEGER NOT NULL DEFAULT 0 CHECK (fl_bloqueado IN (0, 1)),
                    dt_criacao      TEXT NOT NULL DEFAULT (datetime('now')),
                    password        TEXT NOT NULL
                );
                '''
            )
        except sqlite3.Error as e:
            print(f"Erro ao criar tabela usuarios: {e}")
        return None

    
    def add_test_users(self) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            hashed_password = generate_password_hash("senha123", method="pbkdf2:sha256")
            hashed_password2 = generate_password_hash("12345", method="pbkdf2:sha256")

            data = [(   
                        'teste user', 
                        'teste_user', 
                        'teste@teste',
                        'Bibliotecário',
                        hashed_password
                    ),
                    (   
                        'Zeus Teste', 
                        'Nagass', 
                        'nagas@teste.com',
                        'Usuário',
                        hashed_password
                    )
                   ]
            cursor.executemany(
                '''INSERT INTO usuarios 
                        (nome_completo, 
                         username, 
                         email,
                         perfil,
                         password) 
                VALUES (?, ?, ?, ?, ?)''', data
                )
            conn.commit()
            print("Usuário de teste adicionado com sucesso.")
        except sqlite3.IntegrityError as e:
            print("Erro ao adicionar usuário: {e}.")
        except sqlite3.Error as e:
            print(f"Erro ao adicionar usuário: {e}")
        return None
    
        
    def add_user(self, nome_completo : str, username : str, email : str, perfil : str, password : str) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            hashed_password = generate_password_hash(password, method="pbkdf2:sha256")
            cursor.execute(
                '''INSERT INTO usuarios 
                        (nome_completo, 
                         username, 
                         email,
                         perfil,
                         password)  
                VALUES (?, ?, ?, ?, ?)''', (nome_completo, username, email, perfil, hashed_password)
            )
            conn.commit()
            return True, f"Usuário { username } cadastrado com sucesso!"
        except sqlite3.Error as e:
            return(False, f"Erro: { e }")
        return None
        
    
    def edit_user(self, nome_completo : str, username : str | None, email : str | None, perfil : str, password : str | None, id : str | None) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            hashed_password = generate_password_hash(password, method="pbkdf2:sha256")
            cursor.execute(
                '''
                UPDATE usuarios SET nome_completo=?, username=?, email=?, perfil=?, password=? WHERE id = ? 
                ''', (nome_completo, username, email, perfil, hashed_password, id)
            )
            conn.commit()
            return True, f"Usuário { username } editado com sucesso!"
        except sqlite3.Error as e:
            return(False, f"Erro: { e }")
        return None
    
    
    def delete_user(self, id : str | None) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                '''
                DELETE FROM usuarios WHERE id = ? 
                ''', (id,)
            )
            conn.commit()
            return True, f"Usuário com id { id } deletado com sucesso!"
        except sqlite3.Error as e:
            return(False, f"Erro: { e }")
        return None
        

    def find_usuarios(self) -> list[sqlite3.Row]:
        user_data: list[sqlite3.Row] = []
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM usuarios")
            user_data = cursor.fetchall()
        except sqlite3.Error as e:
            print(f"Erro: {e}")
        return user_data
    
        
    def find_user_by_username(self, username: str) -> sqlite3.Row | None:
        user_data: sqlite3.Row | None = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM usuarios WHERE username = ?", (username,))
            user_data = cursor.fetchone()
        except sqlite3.Error as e:
            print(f"Erro ao buscar por username: {e}")
        return user_data

    
    def find_user_by_id(self, user_id: str) -> sqlite3.Row | None:
        user_data: sqlite3.Row | None = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM usuarios WHERE id = ?", (user_id,))
            user_data = cursor.fetchone()
        except sqlite3.Error as e:
            print(f"Erro ao buscar por ID: {e}")
        return user_data


    def create_table_autores(self) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('DROP TABLE IF EXISTS autores')
            cursor.execute(
                '''
                CREATE TABLE IF NOT EXISTS autores (
                    id      INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome    TEXT NOT NULL UNIQUE
                );
                '''
            )
        except sqlite3.Error as e:
            print(f"Erro ao criar tabela autores: {e}")
        return None

        
    def add_test_autors(self) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            data = [(   
                        'J. R.R. Tolkien', 
                    ),
                    (   
                        'Phillip K. Dickens', 
                    ),
                    (   
                        'Antoine de Saint\\'Exupery', 
                    )
                   ]
            cursor.executemany(
                '''INSERT INTO autores 
                        (nome) 
                VALUES (?)''', data
                )
            conn.commit()
            print("Autor de teste adicionado com sucesso.")
        except sqlite3.IntegrityError:
            print("Autor de teste já existe.")
        except sqlite3.Error as e:
            print(f"Erro ao adicionar Autor: {e}")
        return None


 
    def add_autor(self, nome : str) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                '''
                    INSERT INTO autores (nome)
                    VALUES (?)
                ''', (nome)
            )
            conn.commit()
            return True, f"Autor { nome } cadastrado com sucesso!"
        except sqlite3.Error as e:
            return(False, f"Erro: { e }")


    def edit_autor(self, nome : str, id : int) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                '''
                UPDATE autor SET nome=? WHERE id = ? 
                ''', (nome, id)
            )
            conn.commit()
            return True, f"Autor { nome } editado com sucesso!"
        except sqlite3.Error as e:
            return(False, f"Erro: { e }")
        return None
    
    
    def delete_autor(self, id : str | None) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                '''
                DELETE FROM autor WHERE id = ? 
                ''', (id,)
            )
            conn.commit()
            return True, f"Autor com id { id } deletado com sucesso!"
        except sqlite3.Error as e:
            return(False, f"Erro: { e }")
        return None


    def create_table_books(self) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('DROP TABLE IF EXISTS books')
            cursor.execute(
                '''
                CREATE TABLE IF NOT EXISTS books (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    isbn        TEXT UNIQUE,
                    titulo      TEXT NOT NULL,
                    editora     TEXT,
                    edicao      INTEGER,
                    ano         INT,
                    dt_criacao  TEXT NOT NULL DEFAULT (datetime('now'))
                );
                '''
            )
        except sqlite3.Error as e:
            print(f"Erro ao criar tabela livros: { e }")
        return None
    

    def add_test_books(self) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()


                #    isbn        TEXT UNIQUE
                #    titulo      TEXT NOT NULL,
                #    editora     TEXT,
                #    edicao
                #    ano   
            data = [('12345', 'O Senhor dos Anéis', 'Editora Abril', 1, 1956),
                    ('98765', 'O Pequeno Príncipe', 'Editora Abril', 2, 1945),
                    ('456987', 'A Bota do Bode',    'Editora Abril', 3, 1994),
                    ('789321', 'Eye In The Sky',    'Editora Abril', 4, 1962),
                    
                    ]
            cursor.executemany(
                '''INSERT INTO books (isbn, titulo, edicao, editora, ano) 
                VALUES (?, ?, ?, ?, ?)''', data
            )
            conn.commit()
            print("Livros de teste cadastrados com sucesso!")
        except sqlite3.Error as e:
            print(f"Erro: { e }")
        return None


    def add_book(self, isbn : str, titulo : str | None, editora : str | None, edicao : int | None, ano : str | None) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                '''INSERT INTO books (titulo, autor, editora, edicao, ano) 
                VALUES (?, ?, ?, ?, ?)''', (isbn, titulo, editora, edicao, ano)
            )
            conn.commit()
            return True, f"Livro { titulo } cadastrado com sucesso!"
        except sqlite3.Error as e:
            print(f"Erro: { e }")
        return None
    
        
    def edit_book(self, isbn : str, titulo : str | None, editora : str | None, edicao : int | None, ano : int, id : str | None) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                '''
                UPDATE books SET isbn=?, titulo=?, editora=?, edicao=?, ano=? WHERE id = ? 
                ''', (isbn, titulo, edicao, editora, ano, id)
            )
            conn.commit()
            return True, f"Livro { titulo } editado com sucesso!"
        except sqlite3.Error as e:
            print(f"Erro: { e }")
        return None

    
    def delete_book(self, id : str | None) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                '''
                DELETE FROM books WHERE id = ? 
                ''', (id,)
            )
            conn.commit()
            return True, f"Livro { id } deletado com sucesso!"
        except sqlite3.Error as e:
            print(f"Erro: { e }")
        return None


    def find_books(self) -> list[sqlite3.Row]:
        books_data: list[sqlite3.Row] = []
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
            '''
                SELECT b.id, b.isbn, b.titulo, b.editora, b.edicao, b.ano, a.nome 
                FROM books b
                LEFT JOIN book_autores ba on b.id = ba.book_id
                LEFT JOIN autores a on a.id = ba.autor_id
            ''')
            
            # SELECT * FROM books')
            books_data = cursor.fetchall()
        except sqlite3.Error as e:
            print(f'Erro ao buscar por username: {e}')
        return books_data

        
    def find_book_by_id(self, id : int) -> sqlite3.Row | None:
        book_data: sqlite3.Row | None = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
            '''
                SELECT b.id, b.isbn, b.titulo, b.editora, b.edicao, b.ano, a.nome 
                FROM books b
                LEFT JOIN book_autores ba on b.id = ba.book_id
                LEFT JOIN autores a on a.id = ba.autor_id
                WHERE b.id = ?
            ''', (id,))
            book_data = cursor.fetchone()
        except sqlite3.Error as e:
            print(f'Erro ao buscar por id: {e}')
        return book_data

        

        
    def create_table_book_autores(self) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('DROP TABLE IF EXISTS book_autores')
            cursor.execute(
                '''
                 CREATE TABLE IF NOT EXISTS book_autores (
                    book_id       INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
                    autor_id     INTEGER NOT NULL REFERENCES autores(id) ON DELETE RESTRICT,
                    PRIMARY KEY (book_id, autor_id)
                );
                '''
            )
        except sqlite3.Error as e:
            print(f"Erro ao criar tabela livros_autores: { e }")
        return None
       

    def add_test_book_autores(self) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            data = [(1, 1),
                    (2, 3),
                    (4, 2)
                    ]
            cursor.executemany(
                '''INSERT INTO book_autores (book_id, autor_id) 
                VALUES (?, ?)''', data
            )
            conn.commit()
            print("Livros associados ao autor com sucesso!")
        except sqlite3.Error as e:
            print(f"Erro: { e }")
        return None
        



if __name__ == '__main__':
    db = DBManager()
    db.get_connection()

    db.create_table_usuarios()
    db.create_table_books()
    db.create_table_autores()
    
    db.add_test_users()
    db.add_test_autors()
    db.add_test_books()
"""
)
    print("DBManager.py criado com sucesso.")
    return None


def create_database_manager() -> None:
    with open('DBManager.py', "w", encoding='utf-8') as f:
        f.write("""

import sqlite3
from flask import Flask, g
from contextlib import contextmanager
from typing import Callable, Generator
from contextlib import closing
from werkzeug.security import generate_password_hash


class DBManager:
    def __init__(self, db_path : str, g_key: str = "_sqlite_conn"):
        self.db_path = db_path
        self.g_key = g_key


    def init_app(self, app: Flask) -> None:
        '''Registra o fechamento automático da conexão ao fim de cada requisição.'''
        app.teardown_appcontext(self.close_connection)


    def get_connection(self) -> sqlite3.Connection:
        '''Reutiliza a conexção de injetada ou caso não exista abre uma nova.'''
        conn = g.get(self.g_key)
        if conn is None:
            conn = self.create_connection()
            setattr(g, self.g_key, conn)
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


    def close_connection(self, error: BaseException | None = None) -> None:
        conn = g.pop(self.g_key, None)
        if conn is not None:
            conn.close()
            print('Conexão fechada.')

    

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
            print('Tabela usuarios criada com sucesso!')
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
            print('Tabela autores criada com sucesso!')
        except sqlite3.Error as e:
            print(f"Erro ao criar tabela autores: {e}")
        return None

        
    def add_test_autors(self) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            data = [('J. R.R. Tolkien',),
                    ('Phillip K. Dickens',),
                    ('Antoine de Saint\\'Exupery',)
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

        
    def find_autores(self) -> sqlite3.Row | None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('''SELECT id, nome FROM autores;''')
            autores = cursor.fetchall()
        except sqlite3.Error as e:
            print(f"Erro: {e}")
        return autores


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
            print('Tabela books criada com sucesso!')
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
                '''INSERT INTO books (isbn, titulo, editora, edicao, ano) 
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
                ''', (isbn, titulo, editora, edicao, ano, id)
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
                SELECT
                    b.id,
                    b.isbn,
                    b.titulo,
                    b.editora,
                    b.edicao,
                    b.ano,
                    a.nome,
                    COUNT(DISTINCT bc.id) AS nr_copias,
                    COUNT(bc.id) FILTER (WHERE bc.status = 'disponível') AS copias_disponiveis,
                    COUNT(DISTINCT bc.id) FILTER (WHERE bc.status IS NOT 'disponível') AS copias_indisponiveis
                FROM books b
                    LEFT JOIN book_autores ba ON b.id = ba.book_id
                    LEFT JOIN autores a ON a.id = ba.autor_id
                    LEFT JOIN book_copies bc ON b.id = bc.book_id
                GROUP BY b.id, a.id
                ORDER BY b.id;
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
                SELECT b.id, b.isbn, b.titulo, b.editora, b.edicao, b.ano, a.nome as autor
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
            print('Tabela book_autores criada com sucesso!')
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
        


    def create_table_book_copies(self) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('DROP TABLE IF EXISTS book_copies')
            cursor.execute(
                '''
                    CREATE TABLE IF NOT EXISTS book_copies (
                        id            INTEGER PRIMARY KEY AUTOINCREMENT,
                        book_id       INTEGER NOT NULL REFERENCES books(id) ON DELETE RESTRICT,
                        qr_code       TEXT     NOT NULL UNIQUE,
                        condicao     TEXT     NOT NULL DEFAULT 'good' 
                                            CHECK (condicao IN ('novo', 'bom', 'desgastado', 'danificado')),
                        status        TEXT    NOT NULL DEFAULT 'disponível'
                                            CHECK (status IN ('disponível', 'emprestado', 'reservado', 'perdido')),
                        created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
                    );
                '''
            )
            print('Tabela book_copies criada com sucesso!')
        except sqlite3.Error as e:
            print(f"Erro ao criar tabela book_copies: { e }")
        return None      

        
    def add_book_copy(self, book_id : str, qr_code :  str, condicao : str, status : str, titulo : str = 'Título não fornecido') -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                '''
                    INSERT INTO book_copies (book_id, qr_code, condicao, status)
                    VALUES (?, ?, ?, ?)
                ''', (book_id, qr_code, condicao, status)
            )
            conn.commit()
            return True, f"Cópia do livro '{ titulo }' cadastrado com sucesso!"
        except sqlite3.Error as e:
            print(f"Erro ao criar adicionar cópia do livro '{ titulo }': { e }")
            return(False, f"Erro: { e }")

        
    def create_table_emprestimos(self) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('DROP TABLE IF EXISTS emprestimos')
            cursor.execute(
                '''
                    CREATE TABLE IF NOT EXISTS emprestimos (
                    id            INTEGER PRIMARY KEY AUTOINCREMENT,
                    copy_id       INTEGER NOT NULL REFERENCES book_copies(id) ON DELETE RESTRICT,
                    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                    loaned_at     TEXT    NOT NULL DEFAULT (datetime('now')),
                    due_at        TEXT    NOT NULL,
                    returned_at   TEXT,
                    renewals      INTEGER NOT NULL DEFAULT 0 CHECK (renewals >= 0),
                    fine_cents    INTEGER NOT NULL DEFAULT 0 CHECK (fine_cents >= 0),
                    CHECK (returned_at IS NULL OR returned_at >= loaned_at)
                );
                '''
            )
            print('Tabela emprestimos criada com sucesso!')
        except sqlite3.Error as e:
            print(f"Erro ao criar tabela emprestimos: { e }")
        return None  

        
    def create_index_idx_loans_active_copy(self) -> None:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                '''
                    -- Garante no máximo 1 empréstimo ativo por exemplar físico
                    CREATE UNIQUE INDEX IF NOT EXISTS idx_loans_active_copy
                        ON emprestimos(copy_id)
                        WHERE returned_at IS NULL;
                '''
            )
            print('Índice create_index_idx_loans_active_copy criado com sucesso!')
        except sqlite3.Error as e:
            print(f"Erro ao criar índice create_index_idx_loans_active_copy: { e }")
        return None  



if __name__ == '__main__':
    db = DBManager()
    db.get_connection()

    db.create_table_usuarios()
    db.create_table_books()
    db.create_table_autores()
    db.create_table_book_autores()
    db.create_table_book_copies()
    db.create_table_emprestimos()
    db.create_index_idx_loans_active_copy()
    
    db.add_test_users()
    db.add_test_autors()
    db.add_test_books()
    db.add_test_book_autores()

"""
)
    print("DBManager.py criado com sucesso.")
    return None
import sqlalchemy
from sqlalchemy import create_engine, Column, Integer, String, Numeric, Text, TIMESTAMP, ForeignKey
# Importação do declarative_base atualizada para o SQLAlchemy 2.0
from sqlalchemy.orm import sessionmaker, relationship, declarative_base
from sqlalchemy.sql import func

# --- Configuração do Banco de Dados ---

# Atualize esta linha com seus dados do PostgreSQL
# formato: "postgresql://USUARIO:SENHA@HOST:PORTA/NOME_DO_BANCO"
basedir = os.path.abspath(os.path.dirname(__file__))
DATABASE_URL = 'sqlite:///' + os.path.join(basedir, 'cupcakes.db')

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Sintaxe atualizada para SQLAlchemy 2.0
Base = declarative_base()

# --- Definição dos Modelos (Tabelas com snake_case) ---

class Usuario(Base):
    __tablename__ = "usuarios"
    
    # Nomes de colunas atualizados para snake_case
    id_usuario = Column(Integer, primary_key=True)
    nome = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False, unique=True)
    senha = Column(String(255), nullable=False) 

    # Relacionamentos
    pedidos = relationship("Pedido", back_populates="usuario")
    avaliacoes = relationship("Avaliacao", back_populates="usuario")

class Produto(Base):
    __tablename__ = "produtos"
    
    id_produto = Column(Integer, primary_key=True)
    nome = Column(String(100), nullable=False)
    descricao = Column(Text)
    preco = Column(Numeric(10, 2), nullable=False)
    imagem_url = Column(String(255))
    estoque = Column(Integer, nullable=False, default=0)

    # Relacionamentos
    itens_pedido = relationship("ItemPedido", back_populates="produto")
    avaliacoes = relationship("Avaliacao", back_populates="produto")

class Pedido(Base):
    __tablename__ = "pedidos"
    
    id_pedido = Column(Integer, primary_key=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    data_pedido = Column(TIMESTAMP, server_default=func.now())
    status = Column(String(50), nullable=False, default="Em preparação")
    total = Column(Numeric(10, 2), nullable=False)
    metodo_pagamento = Column(String(50))

    # Relacionamentos
    usuario = relationship("Usuario", back_populates="pedidos")
    itens = relationship("ItemPedido", back_populates="pedido")

class ItemPedido(Base):
    __tablename__ = "itenspedido"
    
    id_item_pedido = Column(Integer, primary_key=True)
    # Chaves estrangeiras atualizadas para snake_case
    id_pedido = Column(Integer, ForeignKey("pedidos.id_pedido"), nullable=False)
    id_produto = Column(Integer, ForeignKey("produtos.id_produto"), nullable=False)
    quantidade = Column(Integer, nullable=False)
    preco_unitario = Column(Numeric(10, 2), nullable=False)

    # Relacionamentos
    pedido = relationship("Pedido", back_populates="itens")
    produto = relationship("Produto", back_populates="itens_pedido")

class Avaliacao(Base):
    __tablename__ = "avaliacoes"
    
    id_avaliacao = Column(Integer, primary_key=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    id_produto = Column(Integer, ForeignKey("produtos.id_produto"), nullable=False)
    nota = Column(Integer, nullable=False) # De 1 a 5
    comentario = Column(Text)
    data_avaliacao = Column(TIMESTAMP, server_default=func.now())

    # Relacionamentos
    usuario = relationship("Usuario", back_populates="avaliacoes")
    produto = relationship("Produto", back_populates="avaliacoes")

# --- Função para criar as tabelas no banco ---
def criar_tabelas():
    # Esta função irá criar as tabelas no banco de dados, se elas não existirem.
    print("Tentando criar tabelas...")
    Base.metadata.create_all(bind=engine)
    print("Tabelas criadas (se não existiam).")

if __name__ == "__main__":
    criar_tabelas()
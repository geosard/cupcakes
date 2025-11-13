# seed.py
from models import SessionLocal, Produto, Base, engine, ItemPedido, Avaliacao
import sys

# Garante que as tabelas existam
Base.metadata.create_all(bind=engine)

db_session = SessionLocal()

print("Iniciando o script de seed...")

try:
    # 1. Limpa as tabelas filhas primeiro (CORREÇÃO DO Foreign Key Violation)
    db_session.query(ItemPedido).delete()
    db_session.query(Avaliacao).delete()
    print("Itens de Pedido e Avaliações antigos limpos.")
    
    # 2. Limpa a tabela PAI (Produtos)
    db_session.query(Produto).delete()
    print("Produtos antigos limpos.")

    # NOVOS PRODUTOS (TOTAL DE 6)
    produto1 = Produto(
        nome="Red Velvet",
        descricao="Cupcake de red velvet com cobertura cremosa de cream cheese.",
        preco=12.00,
        imagem_url="/static/images/red_velvet.jpg", 
        estoque=10
    )
    
    produto2 = Produto(
        nome="Baunilha",
        descricao="Cupcake de baunilha clássico com cobertura de chocolate branco.",
        preco=12.00,
        imagem_url="/static/images/baunilha.jpg", 
        estoque=15
    )
    
    produto3 = Produto(
        nome="Cupcake Limão",
        descricao="Cupcake de limão siciliano com merengue suíço. Cítrico e leve.",
        preco=10.00,
        imagem_url="/static/images/limao.jpg", 
        estoque=5
    )
    
    produto4 = Produto(
        nome="Chocolate Intenso",
        descricao="Cupcake 70% cacau com recheio de ganache e raspas de chocolate.",
        preco=14.50,
        imagem_url="/static/images/chocolate.jpg", 
        estoque=20
    )
    
    produto5 = Produto(
        nome="Café com Caramelo",
        descricao="Cupcake de café macio com calda de caramelo salgado.",
        preco=13.00,
        imagem_url="/static/images/cafe.jpg", 
        estoque=8
    )
    
    produto6 = Produto(
        nome="Morango e Nata",
        descricao="Cupcake de morango com recheio de nata e morangos frescos picados.",
        preco=11.50,
        imagem_url="/static/images/morango.jpg", 
        estoque=12
    )
    
    db_session.add_all([produto1, produto2, produto3, produto4, produto5, produto6])
    db_session.commit()
    print("6 novos produtos adicionados com sucesso!")

except Exception as e:
    print(f"Erro ao adicionar produtos: {e}")
    db_session.rollback()

finally:
    db_session.close()
    print("Sessão do banco fechada.")
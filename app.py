from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_bcrypt import Bcrypt
from models import SessionLocal, Usuario, Produto, Pedido, ItemPedido, Avaliacao, engine, Base
from sqlalchemy.orm import joinedload 
from sqlalchemy import func # Importação necessária para calcular a média
from datetime import datetime

# --- Configuração do App Flask ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'uma-chave-secreta-muito-segura-mude-depois'
bcrypt = Bcrypt(app)

# Configurar a sessão do banco de dados
db_session = SessionLocal()

# --- Rotas da Aplicação ---

@app.context_processor
def inject_cart_count():
    count = 0
    if 'carrinho' in session:
        count = sum(session['carrinho'].values())
    return dict(quantidade_carrinho=count)

@app.route('/adicionar_carrinho/<int:id_produto>')
def adicionar_carrinho(id_produto):
    if 'usuario_id' not in session:
        flash('Você precisa estar logado para adicionar itens ao carrinho.', 'error')
        return redirect(url_for('login'))
    produto = db_session.query(Produto).get(id_produto)
    if not produto:
        flash('Produto não encontrado.', 'error')
        return redirect(request.referrer or url_for('catalogo'))
    if 'carrinho' not in session:
        session['carrinho'] = {}
    id_produto_str = str(id_produto)
    quantidade_atual_carrinho = session['carrinho'].get(id_produto_str, 0)
    if quantidade_atual_carrinho + 1 > produto.estoque:
        flash(f'Desculpe, não há estoque suficiente para "{produto.nome}".', 'error')
    else:
        session['carrinho'][id_produto_str] = quantidade_atual_carrinho + 1
        session.modified = True 
        flash(f'"{produto.nome}" foi adicionado ao seu carrinho!', 'success')
    return redirect(request.referrer or url_for('catalogo'))

@app.route('/')
def home():
    produtos = db_session.query(Produto).all()
    return render_template('index.html', lista_de_produtos=produtos)

@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    # ... (Lógica de cadastro) ...
    if request.method == 'POST':
        nome = request.form.get('nome')
        email = request.form.get('email')
        senha = request.form.get('senha')
        confirm_senha = request.form.get('confirm_senha')
        if not nome or not email or not senha or not confirm_senha:
            flash('Todos os campos são obrigatórios.', 'error')
            return redirect(url_for('cadastro'))
        if senha != confirm_senha or len(senha) < 8:
            flash('As senhas não coincidem ou são curtas.', 'error')
            return redirect(url_for('cadastro'))
        usuario_existente = db_session.query(Usuario).filter_by(email=email).first()
        if usuario_existente:
            flash('Este e-mail já está cadastrado.', 'error')
            return redirect(url_for('cadastro'))
        senha_hash = bcrypt.generate_password_hash(senha).decode('utf-8')
        novo_usuario = Usuario(nome=nome, email=email, senha=senha_hash)
        try:
            db_session.add(novo_usuario)
            db_session.commit()
            flash('Conta criada com sucesso! Faça o login.', 'success')
            return redirect(url_for('login'))
        except Exception:
            db_session.rollback()
            flash('Erro ao criar conta.', 'error')
            return redirect(url_for('cadastro'))
    return render_template('cadastro.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        senha = request.form.get('senha')
        if not email or not senha:
            flash('E-mail e senha são obrigatórios.', 'error')
            return redirect(url_for('login'))
        usuario = db_session.query(Usuario).filter_by(email=email).first()
        if usuario and bcrypt.check_password_hash(usuario.senha, senha):
            session['usuario_id'] = usuario.id_usuario
            session['usuario_nome'] = usuario.nome
            flash('Login realizado com sucesso!', 'success')
            return redirect(url_for('catalogo')) 
        else:
            flash('E-mail ou senha inválidos.', 'error')
            return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('usuario_id', None)
    session.pop('usuario_nome', None)
    session.pop('carrinho', None)
    flash('Você saiu da sua conta.', 'info')
    return redirect(url_for('login'))
    
@app.route('/catalogo')
def catalogo():
    produtos = db_session.query(Produto).all()
    return render_template('catalogo.html', lista_de_produtos=produtos)

# --- NOVO: Rota para exibição de detalhes e avaliações ---
@app.route('/produto/<int:id_produto>')
def produto_detalhe(id_produto):
    """Exibe a página de detalhes para um produto específico com notas médias."""
    
    produto = db_session.query(Produto).get(id_produto)
    
    if not produto:
        flash('Produto não encontrado.', 'error')
        return redirect(url_for('catalogo'))
        
    # --- Lógica de Avaliação (História 13 - CA#1) ---
    
    # 1. Calcular a nota média e o total de avaliações
    avg_rating_result = db_session.query(
        func.avg(Avaliacao.nota).label('media_nota'),
        func.count(Avaliacao.id_avaliacao).label('total_avaliacoes')
    ).filter(Avaliacao.id_produto == id_produto).one()

    media_nota = round(float(avg_rating_result.media_nota or 0), 1)
    total_avaliacoes = avg_rating_result.total_avaliacoes

    # 2. Buscar as avaliações e o nome do usuário que avaliou
    avaliacoes_com_usuario = db_session.query(Avaliacao, Usuario.nome).join(
        Usuario, Avaliacao.id_usuario == Usuario.id_usuario
    ).filter(
        Avaliacao.id_produto == id_produto
    ).order_by(Avaliacao.data_avaliacao.desc()).all()
    
    # Renderiza o template 'produto_detalhe.html' com as informações
    return render_template('produto_detalhe.html', 
                           produto=produto,
                           media_nota=media_nota,
                           total_avaliacoes=total_avaliacoes,
                           avaliacoes_com_usuario=avaliacoes_com_usuario) # Novo nome da variável

# --- Rota para Carrinho, Checkout, Rastreio, Meus Pedidos, Avaliação (Mantidas) ---
@app.route('/carrinho')
def carrinho():
    if 'usuario_id' not in session:
        flash('Você precisa estar logado para ver seu carrinho.', 'error')
        return redirect(url_for('login'))
    if 'carrinho' not in session or not session['carrinho']:
        return render_template('carrinho.html', itens_carrinho=[], total_carrinho=0)
    ids_produtos = [int(id_p) for id_p in session['carrinho'].keys()]
    produtos = db_session.query(Produto).filter(Produto.id_produto.in_(ids_produtos)).all()
    itens_carrinho = []
    total_carrinho = 0
    produtos_map = {produto.id_produto: produto for produto in produtos}
    for id_str, quantidade in session['carrinho'].items():
        id_int = int(id_str)
        produto = produtos_map.get(id_int)
        if produto:
            subtotal = produto.preco * quantidade
            total_carrinho += subtotal
            itens_carrinho.append({
                'id_produto': produto.id_produto,
                'nome': produto.nome,
                'preco': produto.preco,
                'imagem_url': produto.imagem_url,
                'quantidade': quantidade,
                'subtotal': subtotal,
                'estoque': produto.estoque
            })
        else:
            session['carrinho'].pop(id_str)
            session.modified = True
    return render_template('carrinho.html', itens_carrinho=itens_carrinho, total_carrinho=total_carrinho)

@app.route('/carrinho/atualizar', methods=['POST'])
def atualizar_carrinho():
    if 'usuario_id' not in session: return redirect(url_for('login'))
    try:
        id_produto = request.form.get('id_produto')
        nova_quantidade = int(request.form.get('quantidade'))
        id_produto_str = str(id_produto)
        if nova_quantidade <= 0:
            flash('A quantidade deve ser pelo menos 1.', 'error')
            return redirect(url_for('carrinho'))
        produto = db_session.query(Produto).get(id_produto)
        if nova_quantidade > produto.estoque:
            flash(f'Estoque insuficiente. Máximo de {produto.estoque} unidades para "{produto.nome}".', 'error')
        elif id_produto_str in session.get('carrinho', {}):
            session['carrinho'][id_produto_str] = nova_quantidade
            session.modified = True
            flash('Quantidade atualizada.', 'success')
    except Exception as e:
        flash(f'Erro ao atualizar carrinho: {e}', 'error')
    return redirect(url_for('carrinho'))

@app.route('/carrinho/remover/<int:id_produto>')
def remover_do_carrinho(id_produto):
    if 'usuario_id' not in session: return redirect(url_for('login'))
    id_produto_str = str(id_produto)
    if 'carrinho' in session and id_produto_str in session['carrinho']:
        session['carrinho'].pop(id_produto_str)
        session.modified = True
        flash('Produto removido do carrinho.', 'success')
    return redirect(url_for('carrinho'))

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'usuario_id' not in session:
        flash('Você precisa estar logado para finalizar o pedido.', 'error')
        return redirect(url_for('login'))
    if 'carrinho' not in session or not session['carrinho']:
        flash('Seu carrinho está vazio.', 'error')
        return redirect(url_for('catalogo'))
    if request.method == 'POST':
        metodo_pagamento = request.form.get('metodo_pagamento')
        if metodo_pagamento == 'cartao':
            if not request.form.get('numero_cartao') or not request.form.get('validade') or not request.form.get('cvv'):
                flash('Por favor, preencha todos os dados do cartão.', 'error')
                return redirect(url_for('checkout'))
        try:
            total_pedido = 0
            itens_para_salvar = []
            ids_produtos = [int(id_p) for id_p in session['carrinho'].keys()]
            produtos = db_session.query(Produto).filter(Produto.id_produto.in_(ids_produtos)).all()
            produtos_map = {produto.id_produto: produto for produto in produtos}
            for id_str, quantidade in session['carrinho'].items():
                id_int = int(id_str)
                produto = produtos_map.get(id_int)
                if not produto or produto.estoque < quantidade:
                    flash(f'Estoque insuficiente para "{produto.nome}". Pedido não finalizado.', 'error')
                    db_session.rollback()
                    return redirect(url_for('carrinho'))
                total_pedido += (produto.preco * quantidade)
                itens_para_salvar.append({
                    'produto': produto,
                    'quantidade': quantidade,
                    'preco_unitario': produto.preco
                })
            novo_pedido = Pedido(
                id_usuario=session['usuario_id'],
                total=total_pedido,
                metodo_pagamento=metodo_pagamento,
                status="Em preparação" 
            )
            db_session.add(novo_pedido)
            db_session.flush() 
            for item in itens_para_salvar:
                novo_item = ItemPedido(
                    id_pedido=novo_pedido.id_pedido,
                    id_produto=item['produto'].id_produto,
                    quantidade=item['quantidade'],
                    preco_unitario=item['preco_unitario']
                )
                db_session.add(novo_item)
                item['produto'].estoque -= item['quantidade']
            db_session.commit()
            session.pop('carrinho', None)
            session.modified = True
            flash('Pedido realizado com sucesso!', 'success')
            return redirect(url_for('confirmacao', id_pedido=novo_pedido.id_pedido))
        except Exception as e:
            db_session.rollback() 
            flash(f'Erro ao processar seu pedido: {e}. Tente novamente.', 'error')
            return redirect(url_for('carrinho'))
    total_carrinho = 0
    if 'carrinho' in session:
        ids_produtos = [int(id_p) for id_p in session['carrinho'].keys()]
        produtos = db_session.query(Produto).filter(Produto.id_produto.in_(ids_produtos)).all()
        produtos_map = {produto.id_produto: produto for produto in produtos}
        for id_str, quantidade in session['carrinho'].items():
            produto = produtos_map.get(int(id_str))
            if produto:
                total_carrinho += (produto.preco * quantidade)
    return render_template('checkout.html', total_carrinho=total_carrinho)

@app.route('/confirmacao/<int:id_pedido>')
def confirmacao(id_pedido):
    if 'usuario_id' not in session: return redirect(url_for('login'))
    pedido = db_session.query(Pedido).filter_by(id_pedido=id_pedido, id_usuario=session['usuario_id']).first()
    if not pedido:
        flash('Pedido não encontrado.', 'error')
        return redirect(url_for('catalogo'))
    return render_template('confirmacao.html', pedido=pedido)

@app.route('/meus_pedidos')
def meus_pedidos():
    if 'usuario_id' not in session:
        flash('Você precisa estar logado para ver seus pedidos.', 'error')
        return redirect(url_for('login'))
    pedidos = db_session.query(Pedido).filter_by(
        id_usuario=session['usuario_id']
    ).order_by(
        Pedido.data_pedido.desc()
    ).options(
        joinedload(Pedido.itens).joinedload(ItemPedido.produto)
    ).all()
    pedidos_com_info = []
    for pedido in pedidos:
        if (datetime.now() - pedido.data_pedido).days > 0:
            status_simulado = 'Entregue'
        else:
            status_simulado = pedido.status
        itens_com_avaliacao = []
        for item in pedido.itens:
            avaliacao_existente = db_session.query(Avaliacao).filter_by(
                id_usuario=session['usuario_id'],
                id_produto=item.id_produto
            ).first()
            itens_com_avaliacao.append({
                'item': item,
                'avaliacao_existente': avaliacao_existente,
                'pode_avaliar': (status_simulado == 'Entregue' and avaliacao_existente is None)
            })
        pedidos_com_info.append({
            'pedido': pedido,
            'itens_com_avaliacao': itens_com_avaliacao,
            'status_simulado': status_simulado
        })
    return render_template('meus_pedidos.html', pedidos_com_info=pedidos_com_info)

@app.route('/pedido/rastreio/<int:id_pedido>')
def rastreio(id_pedido):
    if 'usuario_id' not in session:
        flash('Você precisa estar logado para rastrear um pedido.', 'error')
        return redirect(url_for('login'))
    pedido = db_session.query(Pedido).filter_by(
        id_pedido=id_pedido, 
        id_usuario=session['usuario_id']
    ).options(
        joinedload(Pedido.itens).joinedload(ItemPedido.produto)
    ).first()
    if not pedido:
        flash('Pedido não encontrado ou você não tem acesso a ele.', 'error')
        return redirect(url_for('meus_pedidos'))
    data_base = pedido.data_pedido
    status_rastreio = [
        {'data': data_base.strftime('%d/%m/%Y %H:%M'), 'descricao': 'Pedido Recebido e Pagamento Confirmado.', 'ativo': True},
        {'data': (data_base.replace(minute=data_base.minute + 15)).strftime('%d/%m/%Y %H:%M'), 'descricao': 'Em Preparação na Cozinha.', 'ativo': (pedido.status != 'Cancelado')},
        {'data': (data_base.replace(hour=data_base.hour + 1)).strftime('%d/%m/%Y %H:%M'), 'descricao': 'Pronto para Despacho e Embalagem.', 'ativo': (pedido.status != 'Cancelado' and pedido.status != 'Em preparação')},
        {'data': (data_base.replace(hour=data_base.hour + 2)).strftime('%d/%m/%Y %H:%M'), 'descricao': 'Saiu para Entrega/Transportadora.', 'ativo': (pedido.status == 'Em trânsito' or pedido.status == 'Entregue')},
        {'data': (data_base.replace(hour=data_base.hour + 4)).strftime('%d/%m/%Y %H:%M'), 'descricao': 'Entrega Concluída.', 'ativo': (pedido.status == 'Entregue')},
    ]
    if pedido.status == 'Em preparação':
        status_rastreio[2]['ativo'] = False
        status_rastreio[3]['ativo'] = False
        status_rastreio[4]['ativo'] = False
    return render_template('rastreio.html', pedido=pedido, status_rastreio=status_rastreio)

@app.route('/avaliar_produto/<int:id_produto>', methods=['GET', 'POST'])
def avaliar_produto(id_produto):
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
    produto = db_session.query(Produto).get(id_produto)
    id_usuario = session['usuario_id']
    compra_existente = db_session.query(ItemPedido).join(Pedido).filter(
        ItemPedido.id_produto == id_produto,
        Pedido.id_usuario == id_usuario
    ).first()
    if not produto or not compra_existente:
        flash('Você não pode avaliar este produto (não encontrado ou não comprado).', 'error')
        return redirect(url_for('meus_pedidos'))
    avaliacao_existente = db_session.query(Avaliacao).filter_by(
        id_usuario=id_usuario,
        id_produto=id_produto
    ).first()
    if avaliacao_existente:
        flash('Você já avaliou este produto.', 'info')
        return redirect(url_for('meus_pedidos'))
    if request.method == 'POST':
        nota = request.form.get('nota')
        comentario = request.form.get('comentario')
        try:
            nota_int = int(nota)
            if not (1 <= nota_int <= 5):
                raise ValueError("Nota deve ser entre 1 e 5.")
            nova_avaliacao = Avaliacao(
                id_usuario=id_usuario,
                id_produto=id_produto,
                nota=nota_int,
                comentario=comentario
            )
            db_session.add(nova_avaliacao)
            db_session.commit()
            flash('Sua avaliação foi enviada com sucesso!', 'success')
            return redirect(url_for('meus_pedidos'))
        except ValueError:
            flash('Nota inválida. Por favor, selecione uma nota de 1 a 5.', 'error')
            db_session.rollback()
            return redirect(url_for('avaliar_produto', id_produto=id_produto))
        except Exception as e:
            flash(f'Erro ao salvar avaliação: {e}', 'error')
            db_session.rollback()
            return redirect(url_for('avaliar_produto', id_produto=id_produto))
    return render_template('avaliar_produto.html', produto=produto)

# --- Roda a aplicação ---
if __name__ == '__main__':
    Base.metadata.create_all(bind=engine) 
    app.run(debug=True)
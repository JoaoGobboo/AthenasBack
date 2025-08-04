from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, create_access_token, get_jwt_identity
from app import db
from models.models import Usuario, Eleicao, Candidato, Voto, StatusEleicao, TipoUsuario
from services.blockchain_service import BlockchainService
from datetime import datetime
import hashlib
import secrets

voting_bp = Blueprint('voting', __name__)
blockchain_service = BlockchainService()

# Utilitário para validar endereço Ethereum
def validate_wallet_address(address):
    """Valida formato do endereço da carteira"""
    return address and len(address) == 42 and address.startswith('0x')

def generate_vote_hash(user_id, election_id, candidate_id, timestamp):
    """Gera hash único para o voto"""
    data = f"{user_id}:{election_id}:{candidate_id}:{timestamp}:{secrets.token_hex(16)}"
    return hashlib.sha256(data.encode()).hexdigest()

# ==================== AUTENTICAÇÃO ====================

@voting_bp.route('/auth/login', methods=['POST'])
def login():
    """RF01 - Autenticar usuário via MetaMask"""
    try:
        data = request.get_json()
        wallet_address = data.get('wallet_address', '').lower()
        username = data.get('username')
        
        if not validate_wallet_address(wallet_address):
            return jsonify({'error': 'Endereço de carteira inválido'}), 400
        
        # Buscar ou criar usuário
        user = Usuario.find_by_wallet(wallet_address)
        if not user:
            user = Usuario(
                wallet_address=wallet_address,
                username=username or f"User_{wallet_address[:8]}"
            )
            user.save()
        
        # Atualizar login
        user.update_login()
        
        # Gerar token JWT
        access_token = create_access_token(identity=wallet_address)
        
        return jsonify({
            'success': True,
            'access_token': access_token,
            'user': {
                'id': user.id,
                'wallet_address': user.wallet_address,
                'username': user.username,
                'tipo': user.tipo.value,
                'is_active': user.is_active
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Erro na autenticação: {str(e)}'}), 500

# ==================== ELEIÇÕES ====================

@voting_bp.route('/elections', methods=['GET'])
def get_elections():
    """Listar eleições"""
    try:
        status_filter = request.args.get('status')
        query = Eleicao.query
        
        if status_filter:
            query = query.filter_by(status=StatusEleicao(status_filter))
        
        elections = query.order_by(Eleicao.created_at.desc()).all()
        
        return jsonify({
            'success': True,
            'elections': [
                {
                    **election.to_dict(),
                    'total_votos': election.total_votos,
                    'is_active': election.is_active,
                    'candidatos': [c.to_dict() for c in election.candidatos]
                }
                for election in elections
            ]
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Erro ao listar eleições: {str(e)}'}), 500

@voting_bp.route('/elections', methods=['POST'])
@jwt_required()
def create_election():
    """RF04 - Gerenciar eleições (criar)"""
    try:
        wallet_address = get_jwt_identity()
        user = Usuario.find_by_wallet(wallet_address)
        
        if not user or user.tipo != TipoUsuario.ADMIN:
            return jsonify({'error': 'Acesso negado'}), 403
        
        data = request.get_json()
        
        # Validar dados obrigatórios
        required_fields = ['titulo', 'data_inicio', 'data_fim', 'candidatos']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Campo obrigatório: {field}'}), 400
        
        # Criar eleição
        election = Eleicao(
            titulo=data['titulo'],
            descricao=data.get('descricao', ''),
            data_inicio=datetime.fromisoformat(data['data_inicio'].replace('Z', '+00:00')),
            data_fim=datetime.fromisoformat(data['data_fim'].replace('Z', '+00:00')),
            criador_id=user.id
        )
        election.save()
        
        # Criar candidatos
        for i, candidato_data in enumerate(data['candidatos']):
            candidato = Candidato(
                nome=candidato_data['nome'],
                descricao=candidato_data.get('descricao', ''),
                numero=candidato_data.get('numero', i + 1),
                eleicao_id=election.id
            )
            candidato.save()
        
        # Tentar registrar na blockchain
        try:
            tx_hash = blockchain_service.create_election_on_chain({
                'titulo': election.titulo,
                'descricao': election.descricao,
                'candidatos': [c.to_dict() for c in election.candidatos],
                'data_inicio_timestamp': int(election.data_inicio.timestamp()),
                'data_fim_timestamp': int(election.data_fim.timestamp())
            })
            
            if tx_hash:
                election.blockchain_tx_hash = tx_hash
                election.save()
        
        except Exception as blockchain_error:
            print(f"Erro ao registrar na blockchain: {blockchain_error}")
            # Continua mesmo se falhar na blockchain (para desenvolvimento)
        
        return jsonify({
            'success': True,
            'message': 'Eleição criada com sucesso',
            'election': {
                **election.to_dict(),
                'candidatos': [c.to_dict() for c in election.candidatos]
            }
        }), 201
        
    except Exception as e:
        return jsonify({'error': f'Erro ao criar eleição: {str(e)}'}), 500

@voting_bp.route('/elections/<int:election_id>/activate', methods=['POST'])
@jwt_required()
def activate_election(election_id):
    """Ativar eleição"""
    try:
        wallet_address = get_jwt_identity()
        user = Usuario.find_by_wallet(wallet_address)
        
        if not user or user.tipo != TipoUsuario.ADMIN:
            return jsonify({'error': 'Acesso negado'}), 403
        
        election = Eleicao.query.get_or_404(election_id)
        election.activate()
        
        return jsonify({
            'success': True,
            'message': 'Eleição ativada com sucesso'
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Erro ao ativar eleição: {str(e)}'}), 500

# ==================== VOTAÇÃO ====================

@voting_bp.route('/elections/<int:election_id>/vote', methods=['POST'])
@jwt_required()
def cast_vote(election_id):
    """RF02 - Registrar voto"""
    try:
        wallet_address = get_jwt_identity()
        user = Usuario.find_by_wallet(wallet_address)
        
        if not user or not user.is_active:
            return jsonify({'error': 'Usuário inválido ou inativo'}), 403
        
        # Verificar se pode votar
        if not user.can_vote_in(election_id):
            return jsonify({'error': 'Usuário já votou nesta eleição'}), 400
        
        # Buscar eleição
        election = Eleicao.query.get_or_404(election_id)
        
        if not election.is_active:
            return jsonify({'error': 'Eleição não está ativa'}), 400
        
        data = request.get_json()
        candidate_id = data.get('candidate_id')
        
        if not candidate_id:
            return jsonify({'error': 'Candidato não especificado'}), 400
        
        # Verificar se candidato existe na eleição
        candidate = Candidato.query.filter_by(
            id=candidate_id,
            eleicao_id=election_id
        ).first()
        
        if not candidate:
            return jsonify({'error': 'Candidato não encontrado'}), 404
        
        # Gerar hash do voto
        vote_timestamp = datetime.utcnow()
        vote_hash = generate_vote_hash(user.id, election_id, candidate_id, vote_timestamp)
        
        # Criar voto
        vote = Voto(
            vote_hash=vote_hash,
            timestamp=vote_timestamp,
            usuario_id=user.id,
            eleicao_id=election_id,
            candidato_id=candidate_id
        )
        
        # Tentar registrar na blockchain
        try:
            tx_hash = blockchain_service.cast_vote_on_chain(
                election_id, 
                candidate.numero - 1,  # Index baseado em 0
                user.wallet_address
            )
            
            if tx_hash:
                vote.blockchain_tx_hash = tx_hash
        
        except Exception as blockchain_error:
            print(f"Erro ao registrar voto na blockchain: {blockchain_error}")
            # Continua mesmo se falhar na blockchain (para desenvolvimento)
        
        vote.save()
        
        return jsonify({
            'success': True,
            'message': 'Voto registrado com sucesso',
            'vote_hash': vote_hash,
            'blockchain_tx': vote.blockchain_tx_hash
        }), 201
        
    except Exception as e:
        return jsonify({'error': f'Erro ao registrar voto: {str(e)}'}), 500

# ==================== RESULTADOS ====================

@voting_bp.route('/elections/<int:election_id>/results', methods=['GET'])
def get_election_results(election_id):
    """RF03 - Consultar resultados"""
    try:
        election = Eleicao.query.get_or_404(election_id)
        results = election.get_results()
        
        return jsonify({
            'success': True,
            'election': {
                'id': election.id,
                'titulo': election.titulo,
                'status': election.status.value,
                'total_votos': election.total_votos
            },
            'results': results
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Erro ao obter resultados: {str(e)}'}), 500

# ==================== AUDITORIA ====================

@voting_bp.route('/audit/<vote_hash>', methods=['GET'])
def audit_vote(vote_hash):
    """RF07 - Verificar integridade do voto"""
    try:
        vote = Voto.find_by_hash(vote_hash)
        
        if not vote:
            return jsonify({'error': 'Voto não encontrado'}), 404
        
        # Verificar integridade na blockchain
        blockchain_verified = False
        if vote.blockchain_tx_hash:
            try:
                blockchain_verified = blockchain_service.verify_transaction(vote.blockchain_tx_hash)
            except Exception as e:
                print(f"Erro ao verificar na blockchain: {e}")
        
        audit_data = vote.to_audit_dict()
        audit_data['blockchain_verified'] = blockchain_verified
        
        return jsonify({
            'success': True,
            'audit': audit_data
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Erro na auditoria: {str(e)}'}), 500

@voting_bp.route('/audit/election/<int:election_id>', methods=['GET'])
def audit_election(election_id):
    """Auditoria completa de uma eleição"""
    try:
        election = Eleicao.query.get_or_404(election_id)
        votes = election.votos.all()
        
        audit_summary = {
            'election_id': election_id,
            'title': election.titulo,
            'total_votes': len(votes),
            'blockchain_votes': sum(1 for v in votes if v.blockchain_tx_hash),
            'verified_votes': 0,
            'votes': []
        }
        
        for vote in votes:
            vote_audit = vote.to_audit_dict()
            
            # Verificar na blockchain se possível
            if vote.blockchain_tx_hash:
                try:
                    verified = blockchain_service.verify_transaction(vote.blockchain_tx_hash)
                    vote_audit['blockchain_verified'] = verified
                    if verified:
                        audit_summary['verified_votes'] += 1
                except:
                    vote_audit['blockchain_verified'] = False
            
            audit_summary['votes'].append(vote_audit)
        
        return jsonify({
            'success': True,
            'audit': audit_summary
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Erro na auditoria da eleição: {str(e)}'}), 500
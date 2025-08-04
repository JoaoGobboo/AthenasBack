from app import db
from datetime import datetime
from enum import Enum

class StatusEleicao(Enum):
    RASCUNHO = "rascunho"
    ATIVA = "ativa"
    ENCERRADA = "encerrada"
    CANCELADA = "cancelada"

class TipoUsuario(Enum):
    ELEITOR = "eleitor"
    AUDITOR = "auditor"
    ADMIN = "admin"

# Modelo base com campos comuns
class BaseModel(db.Model):
    __abstract__ = True
    
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def save(self):
        """Salva o modelo no banco"""
        try:
            db.session.add(self)
            db.session.commit()
            return True
        except Exception as e:
            db.session.rollback()
            print(f"Erro ao salvar: {e}")
            return False
    
    def delete(self):
        """Remove o modelo do banco"""
        try:
            db.session.delete(self)
            db.session.commit()
            return True
        except Exception as e:
            db.session.rollback()
            print(f"Erro ao deletar: {e}")
            return False
    
    def to_dict(self):
        """Converte modelo para dicionário"""
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if isinstance(value, datetime):
                value = value.isoformat()
            elif isinstance(value, Enum):
                value = value.value
            result[column.name] = value
        return result

class Usuario(BaseModel):
    """Modelo de usuário - RF01 Autenticar usuário"""
    __tablename__ = 'usuarios'
    
    # Identificação única via carteira blockchain (MetaMask)
    wallet_address = db.Column(db.String(42), unique=True, nullable=False, index=True)
    username = db.Column(db.String(100), nullable=True)
    tipo = db.Column(db.Enum(TipoUsuario), default=TipoUsuario.ELEITOR, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    last_login = db.Column(db.DateTime, nullable=True)
    
    # Relacionamentos
    votos = db.relationship('Voto', backref='usuario', lazy='dynamic')
    eleicoes_criadas = db.relationship('Eleicao', backref='criador', lazy='dynamic')
    
    def __repr__(self):
        return f'<Usuario {self.wallet_address}>'
    
    @classmethod
    def find_by_wallet(cls, wallet_address):
        """Encontra usuário por endereço da carteira"""
        return cls.query.filter_by(wallet_address=wallet_address.lower()).first()
    
    def update_login(self):
        """Atualiza dados de login"""
        self.last_login = datetime.utcnow()
        self.save()
    
    def can_vote_in(self, eleicao_id):
        """Verifica se pode votar na eleição - RF02 Registrar voto"""
        if not self.is_active:
            return False
        
        # Verifica se já votou
        existing_vote = Voto.query.filter_by(
            usuario_id=self.id,
            eleicao_id=eleicao_id
        ).first()
        
        return existing_vote is None

class Eleicao(BaseModel):
    """Modelo de eleição - RF04 Gerenciar eleições"""
    __tablename__ = 'eleicoes'
    
    titulo = db.Column(db.String(200), nullable=False)
    descricao = db.Column(db.Text, nullable=True)
    status = db.Column(db.Enum(StatusEleicao), default=StatusEleicao.RASCUNHO, nullable=False)
    
    # Datas da eleição
    data_inicio = db.Column(db.DateTime, nullable=False)
    data_fim = db.Column(db.DateTime, nullable=False)
    
    # Referências blockchain - RF05 Armazenar metadados
    blockchain_tx_hash = db.Column(db.String(66), nullable=True, index=True)
    contract_election_id = db.Column(db.Integer, nullable=True)
    
    # Chaves estrangeiras
    criador_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    
    # Relacionamentos
    candidatos = db.relationship('Candidato', backref='eleicao', lazy='dynamic', cascade='all, delete-orphan')
    votos = db.relationship('Voto', backref='eleicao', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Eleicao {self.titulo}>'
    
    @property
    def is_active(self):
        """Verifica se a eleição está ativa"""
        now = datetime.utcnow()
        return (
            self.status == StatusEleicao.ATIVA and
            self.data_inicio <= now <= self.data_fim
        )
    
    @property
    def total_votos(self):
        """Total de votos da eleição"""
        return self.votos.count()
    
    def get_results(self):
        """Obtém resultados da eleição - RF03 Consultar resultados"""
        results = []
        for candidato in self.candidatos:
            vote_count = self.votos.filter_by(candidato_id=candidato.id).count()
            results.append({
                'candidato_id': candidato.id,
                'nome': candidato.nome,
                'votos': vote_count,
                'percentual': (vote_count / self.total_votos * 100) if self.total_votos > 0 else 0
            })
        
        return sorted(results, key=lambda x: x['votos'], reverse=True)
    
    def activate(self):
        """Ativa a eleição"""
        self.status = StatusEleicao.ATIVA
        self.save()
    
    def finish(self):
        """Encerra a eleição"""
        self.status = StatusEleicao.ENCERRADA
        self.save()

class Candidato(BaseModel):
    """Modelo de candidato"""
    __tablename__ = 'candidatos'
    
    nome = db.Column(db.String(150), nullable=False)
    descricao = db.Column(db.Text, nullable=True)
    numero = db.Column(db.Integer, nullable=False)
    
    # Chaves estrangeiras
    eleicao_id = db.Column(db.Integer, db.ForeignKey('eleicoes.id'), nullable=False)
    
    # Relacionamentos
    votos = db.relationship('Voto', backref='candidato', lazy='dynamic')
    
    # Constraint para evitar números duplicados na mesma eleição
    __table_args__ = (db.UniqueConstraint('eleicao_id', 'numero', name='_eleicao_numero_candidato'),)
    
    def __repr__(self):
        return f'<Candidato {self.nome} - {self.numero}>'
    
    @property
    def total_votos(self):
        """Total de votos do candidato"""
        return self.votos.count()

class Voto(BaseModel):
    """Modelo de voto - RF02 Registrar voto / RF06 Validar voto"""
    __tablename__ = 'votos'
    
    # Hash único do voto para auditoria - RF07 Verificar integridade
    vote_hash = db.Column(db.String(66), unique=True, nullable=False, index=True)
    
    # Referência à transação blockchain
    blockchain_tx_hash = db.Column(db.String(66), nullable=True, index=True)
    
    # Timestamp do voto
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Chaves estrangeiras
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    eleicao_id = db.Column(db.Integer, db.ForeignKey('eleicoes.id'), nullable=False)
    candidato_id = db.Column(db.Integer, db.ForeignKey('candidatos.id'), nullable=False)
    
    # Constraint para evitar voto duplo
    __table_args__ = (db.UniqueConstraint('usuario_id', 'eleicao_id', name='_one_vote_per_user_per_election'),)
    
    def __repr__(self):
        return f'<Voto {self.vote_hash[:10]}...>'
    
    @classmethod
    def find_by_hash(cls, vote_hash):
        """Encontra voto pelo hash - para auditoria"""
        return cls.query.filter_by(vote_hash=vote_hash).first()
    
    def to_audit_dict(self):
        """Dados para auditoria - RF07 Verificar integridade"""
        return {
            'vote_hash': self.vote_hash,
            'blockchain_tx_hash': self.blockchain_tx_hash,
            'timestamp': self.timestamp.isoformat(),
            'eleicao_id': self.eleicao_id,
            'candidato_numero': self.candidato.numero,
            'verificado': bool(self.blockchain_tx_hash)
        }
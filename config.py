import os
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

class Config:
    """Configurações da aplicação"""
    
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    FLASK_ENV = os.getenv('FLASK_ENV', 'development')
    
    # JWT
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key-change-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = False  # Para desenvolvimento
    
    # Database
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///voting.db')
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_recycle': 300,
        'pool_pre_ping': True
    }
    
    # API
    API_HOST = os.getenv('API_HOST', '0.0.0.0')
    API_PORT = int(os.getenv('API_PORT', 5000))
    
    # CORS
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', 'http://localhost:3000').split(',')
    
    # Blockchain
    WEB3_PROVIDER_URI = os.getenv('WEB3_PROVIDER_URI', 'http://localhost:8545')
    ETHEREUM_NETWORK = os.getenv('ETHEREUM_NETWORK', 'development')
    PRIVATE_KEY = os.getenv('PRIVATE_KEY')
    CONTRACT_ADDRESS = os.getenv('CONTRACT_ADDRESS')
    
    # Segurança
    BCRYPT_ROUNDS = int(os.getenv('BCRYPT_ROUNDS', 12))
    
    @staticmethod
    def validate_config():
        """Valida configurações essenciais"""
        required_vars = ['SECRET_KEY', 'JWT_SECRET_KEY']
        
        if Config.FLASK_ENV == 'production':
            required_vars.extend(['DATABASE_URL', 'WEB3_PROVIDER_URI'])
        
        missing_vars = []
        for var in required_vars:
            if not getattr(Config, var) or getattr(Config, var) in ['dev-secret-key-change-in-production', 'jwt-secret-key-change-in-production']:
                missing_vars.append(var)
        
        if missing_vars:
            raise ValueError(f"Configurações obrigatórias não definidas: {', '.join(missing_vars)}")
        
        return True

# Validar configurações na inicialização
try:
    Config.validate_config()
except ValueError as e:
    if Config.FLASK_ENV == 'production':
        raise e
    else:
        print(f"⚠️  Aviso: {e} (OK para desenvolvimento)")

# Configurações específicas por ambiente
class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_ECHO = True

class ProductionConfig(Config):
    DEBUG = False
    SQLALCHEMY_ECHO = False
    
    # Configurações de segurança para produção
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WEB3_PROVIDER_URI = 'http://localhost:8545'

# Mapear configurações por ambiente
config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig
}

def get_config():
    """Retorna configuração baseada no ambiente"""
    env = os.getenv('FLASK_ENV', 'development')
    return config_by_name.get(env, DevelopmentConfig)
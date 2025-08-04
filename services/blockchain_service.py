from web3 import Web3
from web3.middleware import geth_poa_middleware
from eth_account import Account
import os
import json
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class BlockchainService:
    """Serviço simplificado para interação com blockchain Ethereum"""
    
    def __init__(self):
        # Conectar ao provedor Web3
        provider_uri = os.getenv('WEB3_PROVIDER_URI', 'http://localhost:8545')
        
        try:
            self.w3 = Web3(Web3.HTTPProvider(provider_uri))
            
            # Middleware para Ganache (PoA)
            if os.getenv('ETHEREUM_NETWORK') == 'development':
                self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
            
            # Verificar conexão
            if self.w3.is_connected():
                logger.info(f"Conectado à blockchain - Chain ID: {self.w3.eth.chain_id}")
            else:
                logger.warning(f"Falha ao conectar à blockchain em {provider_uri}")
                self.w3 = None
        
        except Exception as e:
            logger.error(f"Erro ao inicializar blockchain service: {e}")
            self.w3 = None
        
        # Configurar conta padrão
        self.account = None
        private_key = os.getenv('PRIVATE_KEY')
        
        if private_key and self.w3:
            try:
                self.account = Account.from_key(private_key)
                self.w3.eth.default_account = self.account.address
                logger.info(f"Conta configurada: {self.account.address}")
            except Exception as e:
                logger.error(f"Erro ao configurar conta: {e}")
        
        # Endereço do contrato (será configurado quando disponível)
        self.contract_address = os.getenv('CONTRACT_ADDRESS')
        self.contract = None
    
    def is_connected(self) -> bool:
        """Verifica se está conectado à blockchain"""
        return self.w3 is not None and self.w3.is_connected()
    
    def get_balance(self, address: str) -> float:
        """Obtém saldo em ETH de um endereço"""
        if not self.is_connected():
            return 0.0
        
        try:
            balance_wei = self.w3.eth.get_balance(address)
            return self.w3.from_wei(balance_wei, 'ether')
        except Exception as e:
            logger.error(f"Erro ao obter saldo: {e}")
            return 0.0
    
    def is_valid_address(self, address: str) -> bool:
        """Verifica se é um endereço Ethereum válido"""
        return Web3.is_address(address)
    
    def create_election_on_chain(self, election_data: Dict[str, Any]) -> Optional[str]:
        """
        Cria eleição na blockchain
        Por enquanto retorna hash simulado para desenvolvimento
        """
        if not self.is_connected():
            logger.warning("Blockchain não conectada - simulando criação de eleição")
            return self._simulate_transaction()
        
        try:
            # TODO: Implementar chamada real para smart contract quando disponível
            logger.info(f"Criando eleição na blockchain: {election_data['titulo']}")
            
            # Por enquanto, simular transação
            return self._simulate_transaction()
        
        except Exception as e:
            logger.error(f"Erro ao criar eleição na blockchain: {e}")
            return None
    
    def cast_vote_on_chain(self, election_id: int, candidate_index: int, voter_address: str) -> Optional[str]:
        """
        Registra voto na blockchain
        Por enquanto retorna hash simulado para desenvolvimento
        """
        if not self.is_connected():
            logger.warning("Blockchain não conectada - simulando voto")
            return self._simulate_transaction()
        
        try:
            # TODO: Implementar chamada real para smart contract quando disponível
            logger.info(f"Registrando voto na blockchain - Eleição: {election_id}, Candidato: {candidate_index}")
            
            # Por enquanto, simular transação
            return self._simulate_transaction()
        
        except Exception as e:
            logger.error(f"Erro ao registrar voto na blockchain: {e}")
            return None
    
    def verify_transaction(self, tx_hash: str) -> bool:
        """Verifica se uma transação existe e foi bem-sucedida"""
        if not self.is_connected():
            return False
        
        try:
            # Se for hash simulado, retorna True
            if tx_hash.startswith('0xsim'):
                return True
            
            receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            return receipt.status == 1
        
        except Exception as e:
            logger.error(f"Erro ao verificar transação {tx_hash}: {e}")
            return False
    
    def get_transaction_details(self, tx_hash: str) -> Optional[Dict[str, Any]]:
        """Obtém detalhes de uma transação"""
        if not self.is_connected():
            return None
        
        try:
            if tx_hash.startswith('0xsim'):
                return {
                    'hash': tx_hash,
                    'status': 'success',
                    'type': 'simulated',
                    'block_number': 'simulated'
                }
            
            tx = self.w3.eth.get_transaction(tx_hash)
            receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            
            return {
                'hash': tx_hash,
                'status': 'success' if receipt.status == 1 else 'failed',
                'block_number': receipt.blockNumber,
                'gas_used': receipt.gasUsed,
                'from': tx['from'],
                'to': tx['to']
            }
        
        except Exception as e:
            logger.error(f"Erro ao obter detalhes da transação: {e}")
            return None
    
    def _simulate_transaction(self) -> str:
        """Simula hash de transação para desenvolvimento"""
        import secrets
        return f"0xsim{secrets.token_hex(31)}"
    
    def get_network_info(self) -> Dict[str, Any]:
        """Obtém informações da rede"""
        if not self.is_connected():
            return {'connected': False}
        
        try:
            return {
                'connected': True,
                'chain_id': self.w3.eth.chain_id,
                'latest_block': self.w3.eth.block_number,
                'gas_price': self.w3.eth.gas_price,
                'account': self.account.address if self.account else None
            }
        
        except Exception as e:
            logger.error(f"Erro ao obter info da rede: {e}")
            return {'connected': False, 'error': str(e)}
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title VotingContract
 * @dev Smart contract para sistema de votação descentralizado
 * Baseado na arquitetura definida no TCC - Sistema de Votação em Blockchain
 */
contract VotingContract {
    
    // Estrutura para representar uma eleição
    struct Election {
        uint256 id;
        string title;
        string description;
        string[] candidates;
        uint256[] voteCounts;
        uint256 startTime;
        uint256 endTime;
        address creator;
        bool isActive;
        bool exists;
    }
    
    // Estrutura para representar um voto
    struct Vote {
        uint256 electionId;
        uint256 candidateIndex;
        address voter;
        uint256 timestamp;
        bytes32 voteHash;
    }
    
    // Estado do contrato
    uint256 private nextElectionId = 1;
    mapping(uint256 => Election) public elections;
    mapping(address => mapping(uint256 => bool)) public hasVoted;
    mapping(bytes32 => Vote) public votes;
    
    // Arrays para facilitar iteração
    uint256[] public electionIds;
    bytes32[] public voteHashes;
    
    // Eventos
    event ElectionCreated(
        uint256 indexed electionId,
        string title,
        address indexed creator,
        uint256 startTime,
        uint256 endTime
    );
    
    event VoteCast(
        uint256 indexed electionId,
        address indexed voter,
        uint256 candidateIndex,
        bytes32 voteHash,
        uint256 timestamp
    );
    
    event ElectionStatusChanged(
        uint256 indexed electionId,
        bool isActive
    );
    
    // Modificadores
    modifier electionExists(uint256 _electionId) {
        require(elections[_electionId].exists, "Eleicao nao existe");
        _;
    }
    
    modifier electionActive(uint256 _electionId) {
        require(elections[_electionId].isActive, "Eleicao nao esta ativa");
        require(
            block.timestamp >= elections[_electionId].startTime &&
            block.timestamp <= elections[_electionId].endTime,
            "Eleicao fora do periodo de votacao"
        );
        _;
    }
    
    modifier hasNotVoted(uint256 _electionId) {
        require(!hasVoted[msg.sender][_electionId], "Usuario ja votou nesta eleicao");
        _;
    }
    
    modifier validCandidate(uint256 _electionId, uint256 _candidateIndex) {
        require(
            _candidateIndex < elections[_electionId].candidates.length,
            "Indice de candidato invalido"
        );
        _;
    }
    
    /**
     * @dev Cria uma nova eleição
     * @param _title Título da eleição
     * @param _description Descrição da eleição
     * @param _candidates Array com nomes dos candidatos
     * @param _startTime Timestamp de início da votação
     * @param _endTime Timestamp de fim da votação
     */
    function createElection(
        string memory _title,
        string memory _description,
        string[] memory _candidates,
        uint256 _startTime,
        uint256 _endTime
    ) public returns (uint256) {
        require(bytes(_title).length > 0, "Titulo nao pode ser vazio");
        require(_candidates.length > 0, "Deve haver pelo menos um candidato");
        require(_startTime < _endTime, "Data de inicio deve ser anterior ao fim");
        require(_endTime > block.timestamp, "Data de fim deve ser no futuro");
        
        uint256 electionId = nextElectionId++;
        
        // Inicializar contadores de votos
        uint256[] memory voteCounts = new uint256[](_candidates.length);
        
        elections[electionId] = Election({
            id: electionId,
            title: _title,
            description: _description,
            candidates: _candidates,
            voteCounts: voteCounts,
            startTime: _startTime,
            endTime: _endTime,
            creator: msg.sender,
            isActive: true,
            exists: true
        });
        
        electionIds.push(electionId);
        
        emit ElectionCreated(electionId, _title, msg.sender, _startTime, _endTime);
        
        return electionId;
    }
    
    /**
     * @dev Registra um voto em uma eleição
     * @param _electionId ID da eleição
     * @param _candidateIndex Índice do candidato escolhido
     */
    function castVote(uint256 _electionId, uint256 _candidateIndex)
        public
        electionExists(_electionId)
        electionActive(_electionId)
        hasNotVoted(_electionId)
        validCandidate(_electionId, _candidateIndex)
    {
        // Gerar hash único para o voto
        bytes32 voteHash = keccak256(
            abi.encodePacked(
                _electionId,
                _candidateIndex,
                msg.sender,
                block.timestamp,
                blockhash(block.number - 1)
            )
        );
        
        // Registrar o voto
        votes[voteHash] = Vote({
            electionId: _electionId,
            candidateIndex: _candidateIndex,
            voter: msg.sender,
            timestamp: block.timestamp,
            voteHash: voteHash
        });
        
        // Marcar que o usuário já votou
        hasVoted[msg.sender][_electionId] = true;
        
        // Incrementar contador do candidato
        elections[_electionId].voteCounts[_candidateIndex]++;
        
        // Adicionar hash à lista para auditoria
        voteHashes.push(voteHash);
        
        emit VoteCast(_electionId, msg.sender, _candidateIndex, voteHash, block.timestamp);
    }
    
    /**
     * @dev Obtém resultados de uma eleição
     * @param _electionId ID da eleição
     * @return candidates Array com nomes dos candidatos
     * @return voteCounts Array com contagem de votos
     * @return totalVotes Total de votos da eleição
     */
    function getElectionResults(uint256 _electionId)
        public
        view
        electionExists(_electionId)
        returns (
            string[] memory candidates,
            uint256[] memory voteCounts,
            uint256 totalVotes
        )
    {
        Election storage election = elections[_electionId];
        candidates = election.candidates;
        voteCounts = election.voteCounts;
        
        // Calcular total de votos
        totalVotes = 0;
        for (uint256 i = 0; i < voteCounts.length; i++) {
            totalVotes += voteCounts[i];
        }
    }
    
    /**
     * @dev Obtém informações básicas de uma eleição
     * @param _electionId ID da eleição
     */
    function getElection(uint256 _electionId)
        public
        view
        electionExists(_electionId)
        returns (
            string memory title,
            string memory description,
            uint256 startTime,
            uint256 endTime,
            address creator,
            bool isActive,
            uint256 candidateCount
        )
    {
        Election storage election = elections[_electionId];
        return (
            election.title,
            election.description,
            election.startTime,
            election.endTime,
            election.creator,
            election.isActive,
            election.candidates.length
        );
    }
    
    /**
     * @dev Verifica se um voto existe pelo hash
     * @param _voteHash Hash do voto
     */
    function verifyVote(bytes32 _voteHash)
        public
        view
        returns (
            bool exists,
            uint256 electionId,
            uint256 candidateIndex,
            uint256 timestamp
        )
    {
        Vote storage vote = votes[_voteHash];
        exists = vote.timestamp > 0; // Se timestamp > 0, o voto existe
        
        if (exists) {
            electionId = vote.electionId;
            candidateIndex = vote.candidateIndex;
            timestamp = vote.timestamp;
        }
    }
    
    /**
     * @dev Desativa uma eleição (apenas o criador)
     * @param _electionId ID da eleição
     */
    function deactivateElection(uint256 _electionId)
        public
        electionExists(_electionId)
    {
        require(
            elections[_electionId].creator == msg.sender,
            "Apenas o criador pode desativar a eleicao"
        );
        
        elections[_electionId].isActive = false;
        emit ElectionStatusChanged(_electionId, false);
    }
    
    /**
     * @dev Reativa uma eleição (apenas o criador)
     * @param _electionId ID da eleição
     */
    function reactivateElection(uint256 _electionId)
        public
        electionExists(_electionId)
    {
        require(
            elections[_electionId].creator == msg.sender,
            "Apenas o criador pode reativar a eleicao"
        );
        require(
            block.timestamp <= elections[_electionId].endTime,
            "Eleicao ja expirou"
        );
        
        elections[_electionId].isActive = true;
        emit ElectionStatusChanged(_electionId, true);
    }
    
    /**
     * @dev Obtém lista de IDs de todas as eleições
     */
    function getAllElectionIds() public view returns (uint256[] memory) {
        return electionIds;
    }
    
    /**
     * @dev Obtém total de eleições criadas
     */
    function getTotalElections() public view returns (uint256) {
        return electionIds.length;
    }
    
    /**
     * @dev Obtém total de votos registrados
     */
    function getTotalVotes() public view returns (uint256) {
        return voteHashes.length;
    }
    
    /**
     * @dev Verifica se um endereço já votou em uma eleição
     * @param _voter Endereço do eleitor
     * @param _electionId ID da eleição
     */
    function hasUserVoted(address _voter, uint256 _electionId)
        public
        view
        returns (bool)
    {
        return hasVoted[_voter][_electionId];
    }
}
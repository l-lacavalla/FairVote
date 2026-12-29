// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

interface IGroth16Verifier {
    function verifyProof(
        uint[2] calldata _pA,
        uint[2][2] calldata _pB,
        uint[2] calldata _pC,
        uint[4] calldata _pubSignals
    ) external view returns (bool);
}

/**
 * @title FairVote (Multi-Elezione - ZK-SNARK Groth16 + Merkle Tree)
 * @notice Gestisce più elezioni in un unico contratto: creazione elezione,
 *         aggiornamento merkleRoot, verifica prova ZK on-chain, prevenzione
 *         del doppio voto tramite nullifier ed emissione dell'evento VoteCasted.
 */
contract FairVote {
    struct ElectionState {
        bool exists;
        bool votingOpen;
        uint256 merkleRoot;
        uint256 totalVotes;
    }

    IGroth16Verifier public immutable verifier;
    address public owner;

    // electionId (es. UUID convertito in uint256) => stato elezione
    mapping(uint256 => ElectionState) public elections;
    // electionId => nullifierHash => già usato
    mapping(uint256 => mapping(uint256 => bool)) public usedNullifiers;
    // electionId => voteCode => numero di voti
    mapping(uint256 => mapping(uint256 => uint256)) public voteCounts;
    // electionId => lista dei voteCode che hanno ricevuto almeno 1 voto (per scrutinio rapido)
    mapping(uint256 => uint256[]) private electionVoteCodes;

    event ElectionCreated(uint256 indexed electionId, uint256 initialMerkleRoot, bool isOpen);
    event MerkleRootUpdated(uint256 indexed electionId, uint256 indexed newMerkleRoot);
    event VoteCasted(
        uint256 indexed electionId,
        uint256 indexed nullifierHash,
        uint256 indexed voteCode
    );
    event VotingStatusChanged(uint256 indexed electionId, bool isOpen);

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }

    modifier electionExists(uint256 electionId) {
        require(elections[electionId].exists, "Election does not exist");
        _;
    }

    constructor(address _verifierAddress) {
        require(_verifierAddress != address(0), "Invalid verifier address");
        verifier = IGroth16Verifier(_verifierAddress);
        owner = msg.sender;
    }

    /**
     * @notice Registra una nuova elezione on-chain.
     * @param electionId Identificativo univoco dell'elezione (UUID convertito in uint256).
     * @param initialMerkleRoot Radice iniziale del Merkle Tree (può essere 0 finché in draft).
     * @param isOpen Stato iniziale di apertura seggio.
     */
    //La root si aggiorna solo ad apertura del seggio. In registrazione no
    function createElection(
        uint256 electionId,
        uint256 initialMerkleRoot,
        bool isOpen
    ) external onlyOwner {
        require(electionId != 0, "Invalid electionId");
        require(!elections[electionId].exists, "Election already exists");

        elections[electionId] = ElectionState({
            exists: true,
            votingOpen: isOpen,
            merkleRoot: initialMerkleRoot,
            totalVotes: 0
        });

        emit ElectionCreated(electionId, initialMerkleRoot, isOpen);
    }

    /**
     * @notice Aggiorna la radice del Merkle Tree degli elettori autorizzati.
     * @dev Chiamata dal backend FastAPI (es. all'apertura o periodicamente via APScheduler).
     */
    function setMerkleRoot(
        uint256 electionId,
        uint256 newMerkleRoot
    ) external onlyOwner electionExists(electionId) {
        require(newMerkleRoot != 0, "Invalid merkle root");
        elections[electionId].merkleRoot = newMerkleRoot;
        emit MerkleRootUpdated(electionId, newMerkleRoot);
    }

    /**
     * @notice Apre o chiude le votazioni per una specifica elezione.
     */
    function setVotingOpen(
        uint256 electionId,
        bool isOpen
    ) external onlyOwner electionExists(electionId) {
        elections[electionId].votingOpen = isOpen;
        emit VotingStatusChanged(electionId, isOpen);
    }

    /**
     * @notice Registra un voto verificando la prova ZK-SNARK Groth16 on-chain.
     * @param electionId ID dell'elezione.
     * @param _pA Componente A della prova Groth16.
     * @param _pB Componente B della prova Groth16.
     * @param _pC Componente C della prova Groth16.
     * @param nullifierHash Output pubblico del circuito: Poseidon(nullifier, electionId).
     * @param voteCode Codice voto scelto dall'elettore (es. opzione referendum o preferenze codificate > 0).
     */
    function castVote(
        uint256 electionId,
        uint[2] calldata _pA, //tipo di dato calldata per ottimizzare gas
        uint[2][2] calldata _pB, //uint[2][2] per rappresentare la matrice 2x2 della componente B della prova Groth16
        uint[2] calldata _pC,
        uint256 nullifierHash,
        uint256 voteCode
    ) external electionExists(electionId) {
        ElectionState storage election = elections[electionId];
        require(election.votingOpen, "Voting is closed");
        require(election.merkleRoot != 0, "Merkle root not set");
        require(nullifierHash != 0, "Invalid nullifier");
        require(!usedNullifiers[electionId][nullifierHash], "Nullifier already used");
        require(voteCode != 0, "Invalid vote code");

        // Ordine pubSignals di Groth16Verifier: [output (nullifierHash), root, electionId, candidateId/voteCode]
        uint[4] memory pubSignals = [
            nullifierHash,
            election.merkleRoot,
            electionId,
            voteCode
        ];

        require(verifier.verifyProof(_pA, _pB, _pC, pubSignals), "Invalid ZK proof");

        usedNullifiers[electionId][nullifierHash] = true;

        if (voteCounts[electionId][voteCode] == 0) {
            electionVoteCodes[electionId].push(voteCode);
        }
        voteCounts[electionId][voteCode] += 1;
        election.totalVotes += 1;

        emit VoteCasted(electionId, nullifierHash, voteCode);
    }

    /**
     * @notice Restituisce il numero di voti per uno specifico voteCode in un'elezione.
     */
    function getVotes(
        uint256 electionId,
        uint256 voteCode
    ) external view electionExists(electionId) returns (uint256) {
        return voteCounts[electionId][voteCode];
    }

    /**
     * @notice Restituisce tutti i voteCode votati e i rispettivi conteggi per lo scrutinio.
     */
    function getElectionResults(
        uint256 electionId
    )
        external
        view
        electionExists(electionId)
        returns (uint256[] memory codes, uint256[] memory counts)
    {
        uint256[] storage storedCodes = electionVoteCodes[electionId];
        uint256 len = storedCodes.length;
        codes = new uint256[](len);
        counts = new uint256[](len);

        for (uint256 i = 0; i < len; i++) {
            uint256 code = storedCodes[i];
            codes[i] = code;
            counts[i] = voteCounts[electionId][code];
        }
    }
}

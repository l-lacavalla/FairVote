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
 * @title FairVote (PoC - ZK-SNARK Groth16 + Merkle Tree)
 * @notice Gestisce candidati, conteggio dei voti, prevenzione del doppio voto
 *         tramite nullifier, verifica della prova ZK on-chain ed emissione di VoteCasted.
 */
contract FairVote {
    struct Candidate {
        uint256 id;
        string name;
        uint256 voteCount;
    }

    IGroth16Verifier public immutable verifier;
    address public owner;
    uint256 public immutable electionId;
    uint256 public merkleRoot;
    bool public votingOpen;
    uint256 public candidateCount;

    mapping(uint256 => Candidate) public candidates;
    mapping(uint256 => bool) public usedNullifiers;

    event CandidateAdded(uint256 indexed candidateId, string name);
    event MerkleRootUpdated(uint256 indexed newMerkleRoot);
    event VoteCasted(uint256 indexed nullifierHash, uint256 indexed candidateId);
    event VotingStatusChanged(bool isOpen);

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }

    modifier whenVotingOpen() {
        require(votingOpen, "Voting is closed");
        _;
    }

    constructor(
        address _verifierAddress,
        uint256 _electionId,
        uint256 _initialMerkleRoot,
        string[] memory _candidateNames
    ) {
        require(_verifierAddress != address(0), "Invalid verifier address");
        require(_candidateNames.length > 0, "At least one candidate required");

        verifier = IGroth16Verifier(_verifierAddress);
        owner = msg.sender;
        electionId = _electionId;
        merkleRoot = _initialMerkleRoot;
        votingOpen = true;

        for (uint256 i = 0; i < _candidateNames.length; i++) {
            uint256 candidateId = i + 1;
            candidates[candidateId] = Candidate({
                id: candidateId,
                name: _candidateNames[i],
                voteCount: 0
            });
            emit CandidateAdded(candidateId, _candidateNames[i]);
        }
        candidateCount = _candidateNames.length;
    }

    /**
     * @notice Aggiorna la radice del Merkle Tree degli elettori autorizzati.
     * @dev Chiamata dal backend FastAPI dopo la registrazione/autenticazione CIE.
     */
    function setMerkleRoot(uint256 _newMerkleRoot) external onlyOwner {
        require(_newMerkleRoot != 0, "Invalid merkle root");
        merkleRoot = _newMerkleRoot;
        emit MerkleRootUpdated(_newMerkleRoot);
    }

    /**
     * @notice Registra un voto verificando la prova ZK-SNARK Groth16 on-chain.
     * @param _pA Componente A della prova Groth16.
     * @param _pB Componente B della prova Groth16.
     * @param _pC Componente C della prova Groth16.
     * @param nullifierHash Output pubblico del circuito: Poseidon(nullifier, electionId).
     * @param candidateId ID del candidato scelto (1..candidateCount).
     */
    function castVote(
        uint[2] calldata _pA,
        uint[2][2] calldata _pB,
        uint[2] calldata _pC,
        uint256 nullifierHash,
        uint256 candidateId
    ) external whenVotingOpen {
        require(merkleRoot != 0, "Merkle root not set");
        require(nullifierHash != 0, "Invalid nullifier");
        require(!usedNullifiers[nullifierHash], "Nullifier already used");
        require(candidateId >= 1 && candidateId <= candidateCount, "Invalid candidate");

        // Ordine pubSignals di Groth16Verifier: [output (nullifierHash), root, electionId, candidateId]
        uint[4] memory pubSignals = [
            nullifierHash,
            merkleRoot,
            electionId,
            candidateId
        ];

        require(verifier.verifyProof(_pA, _pB, _pC, pubSignals), "Invalid ZK proof");

        usedNullifiers[nullifierHash] = true;
        candidates[candidateId].voteCount += 1;

        emit VoteCasted(nullifierHash, candidateId);
    }

    /**
     * @notice Consente al proprietario di aprire o chiudere la votazione.
     * @param _isOpen Stato desiderato della votazione (true = aperta, false = chiusa).
     */
    function setVotingOpen(bool _isOpen) external onlyOwner {
        votingOpen = _isOpen;
        emit VotingStatusChanged(_isOpen);
    }

    function getVotes(uint256 candidateId) external view returns (uint256) {
        require(candidateId >= 1 && candidateId <= candidateCount, "Invalid candidate");
        return candidates[candidateId].voteCount;
    }
}

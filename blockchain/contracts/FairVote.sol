// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/**
 * @title FairVote (PoC - Step 1)
 * @notice Gestisce candidati, conteggio dei voti, prevenzione del doppio voto
 *         tramite nullifier ed emissione dell'evento VoteCasted.
 *         Nello Step 2 verrà integrato il contratto Verifier.sol (Groth16 ZK-SNARK).
 */
contract FairVote {
    struct Candidate {
        uint256 id;
        string name;
        uint256 voteCount;
    }

    address public owner;
    uint256 public immutable electionId;
    bool public votingOpen;
    uint256 public candidateCount;

    mapping(uint256 => Candidate) public candidates;
    mapping(bytes32 => bool) public usedNullifiers;

    event CandidateAdded(uint256 indexed candidateId, string name);
    event VoteCasted(bytes32 indexed nullifierHash, uint256 indexed candidateId);
    event VotingStatusChanged(bool isOpen);

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }

    modifier whenVotingOpen() {
        require(votingOpen, "Voting is closed");
        _;
    }

    constructor(uint256 _electionId, string[] memory _candidateNames) {
        require(_candidateNames.length > 0, "At least one candidate required");
        owner = msg.sender;
        electionId = _electionId;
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
     * @notice Registra un voto associato a un nullifierHash univoco.
     * @param nullifierHash Hash pubblico derivato da Nullifier + ElectionID.
     * @param candidateId ID del candidato scelto (1..candidateCount).
     */
    function castVote(bytes32 nullifierHash, uint256 candidateId) external whenVotingOpen {
        require(nullifierHash != bytes32(0), "Invalid nullifier");
        require(!usedNullifiers[nullifierHash], "Nullifier already used");
        require(candidateId >= 1 && candidateId <= candidateCount, "Invalid candidate");

        usedNullifiers[nullifierHash] = true;
        candidates[candidateId].voteCount += 1;

        emit VoteCasted(nullifierHash, candidateId);
    }

    function setVotingOpen(bool _isOpen) external onlyOwner {
        votingOpen = _isOpen;
        emit VotingStatusChanged(_isOpen);
    }

    function getVotes(uint256 candidateId) external view returns (uint256) {
        require(candidateId >= 1 && candidateId <= candidateCount, "Invalid candidate");
        return candidates[candidateId].voteCount;
    }
}

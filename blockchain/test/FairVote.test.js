const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("FairVote (Step 1 - senza ZKP)", function () {
  async function deployFairVoteFixture() {
    const [owner, proxyBackend, otherAccount] = await ethers.getSigners();
    const electionId = 2026;
    const candidateNames = ["Lista A", "Lista B", "Scheda Bianca"];

    const FairVote = await ethers.getContractFactory("FairVote");
    const fairVote = await FairVote.deploy(electionId, candidateNames);

    return { fairVote, owner, proxyBackend, otherAccount, electionId };
  }

  it("inizializza candidati ed elezione aperta", async function () {
    const { fairVote, electionId } = await deployFairVoteFixture();

    expect(await fairVote.electionId()).to.equal(electionId);
    expect(await fairVote.votingOpen()).to.equal(true);
    expect(await fairVote.candidateCount()).to.equal(3);

    const cand1 = await fairVote.candidates(1);
    expect(cand1.name).to.equal("Lista A");
    expect(cand1.voteCount).to.equal(0);
  });

  it("registra un voto valido ed emette l'evento VoteCasted", async function () {
    const { fairVote, proxyBackend } = await deployFairVoteFixture();
    const nullifierHash = ethers.keccak256(ethers.toUtf8Bytes("nullifier-elettore-1"));

    await expect(fairVote.connect(proxyBackend).castVote(nullifierHash, 2))
      .to.emit(fairVote, "VoteCasted")
      .withArgs(nullifierHash, 2);

    expect(await fairVote.getVotes(2)).to.equal(1);
    expect(await fairVote.usedNullifiers(nullifierHash)).to.equal(true);
  });

  it("blocca il doppio voto con lo stesso nullifierHash", async function () {
    const { fairVote, proxyBackend } = await deployFairVoteFixture();
    const nullifierHash = ethers.keccak256(ethers.toUtf8Bytes("nullifier-elettore-1"));

    await fairVote.connect(proxyBackend).castVote(nullifierHash, 1);

    await expect(
      fairVote.connect(proxyBackend).castVote(nullifierHash, 2)
    ).to.be.revertedWith("Nullifier already used");

    expect(await fairVote.getVotes(1)).to.equal(1);
    expect(await fairVote.getVotes(2)).to.equal(0);
  });

  it("rifiuta candidati inesistenti e voti ad elezione chiusa", async function () {
    const { fairVote, owner, otherAccount } = await deployFairVoteFixture();
    const n1 = ethers.keccak256(ethers.toUtf8Bytes("n1"));
    const n2 = ethers.keccak256(ethers.toUtf8Bytes("n2"));

    await expect(fairVote.castVote(n1, 99)).to.be.revertedWith("Invalid candidate");

    await expect(
      fairVote.connect(otherAccount).setVotingOpen(false)
    ).to.be.revertedWith("Only owner");

    await fairVote.connect(owner).setVotingOpen(false);
    await expect(fairVote.castVote(n2, 1)).to.be.revertedWith("Voting is closed");
  });
});

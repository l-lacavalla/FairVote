//path e fileURLToPath sono necessari per risolvere i percorsi dei file in Node.js 
import path from "node:path";
import { fileURLToPath } from "node:url";
//expect per testare gli output e le asserzioni 
import { expect } from "chai";
//network per creare un'istanza di Hardhat con ethers.js
import { network } from "hardhat";
//snarkjs per generare le prove zk-SNARK Groth16
import * as snarkjs from "snarkjs";
//circomlibjs per costruire Poseidon hash function, che serve per matchare quella di circom
import { buildPoseidon } from "circomlibjs";

//inizializza la rete evm locale simulata, estrae ethers per interagire coi contratti e gli account
const { ethers } = await network.create();

const __dirname = path.dirname(fileURLToPath(import.meta.url));
//puntano a due file (vote.wasm e vote_final.zkey) generati da circom e snarkjs
const WASM_PATH = path.resolve(__dirname, "../circuits/build/vote_js/vote.wasm"); //calcola i valori intermedi del circuito, il witness 
const ZKEY_PATH = path.resolve(__dirname, "../circuits/build/vote_final.zkey"); //contiene la chiave pubblica e privata per generare e verificare le prove zk-SNARK Groth16 (chiave del trusted setup)

const TREE_LEVELS = 4; //uguale a quello in circom sennò hai due alberi di altezze diverse

/**
 * Costruisce un Merkle Tree binario di profondità `TREE_LEVELS` usando Poseidon(2)
 * e restituisce la root + la funzione per estrarre la Merkle proof di una foglia.
 */
function buildMerkleTree(poseidon, leaves) {
  const F = poseidon.F; //definisce il campo finito su cui opera Poseidon hash, (bn128), come un array di byte, scomodo
  const hash2 = (left, right) => F.toObject(poseidon([left, right])); //converte l'output di Poseidon in un BigInt, così da poterlo usare come foglia o nodo dell'albero

  const maxLeaves = 2 ** TREE_LEVELS; //numero massimo di foglie dell'albero, 2^4 = 16
  const paddedLeaves = [...leaves]; //copia le foglie fornite in un nuovo array, così da non modificare l'array originale
  while (paddedLeaves.length < maxLeaves) {
    paddedLeaves.push(0n); //se le foglie fornite sono meno di 16, aggiunge foglie nulle (0n) fino a raggiungere 16 foglie
  }

  const layers = [paddedLeaves]; //array di array con le 16 foglie iniziali
  for (let level = 0; level < TREE_LEVELS; level++) {
    const current = layers[level];
    const next = [];
    for (let i = 0; i < current.length; i += 2) {
      next.push(hash2(current[i], current[i + 1])); //hash a coppie (i+=2) e push nell'array next
    }
    layers.push(next);
  }

  const root = layers[TREE_LEVELS][0]; //senza [0] sarebbe un array di un solo elemento, non il valore della root

  function getProof(leafIndex) {
    const pathElements = [];
    const pathIndices = [];
    let idx = leafIndex;

    for (let level = 0; level < TREE_LEVELS; level++) {
      const isRightNode = idx % 2;
      const siblingIdx = isRightNode ? idx - 1 : idx + 1;
      pathElements.push(layers[level][siblingIdx].toString()); //inserisce allo stesso livello l'hash del nodo fratello della foglia corrente
      pathIndices.push(isRightNode); //1 (destra) o 0 (sinistra)
      idx = Math.floor(idx / 2); //passa al livello successivo
    }

    return { pathElements, pathIndices };
  }

  return { root, getProof };
}

/**
 * Converte un UUID (es. quello di PostgreSQL/FastAPI) in uint256 / BigInt per Solidity e Circom.
 */
function uuidToUint256(uuid) {
  return BigInt("0x" + uuid.replace(/-/g, ""));
}

/**
 * Genera la prova Groth16 dal circuito Wasm e la formatta per Solidity (`pA, pB, pC, pubSignals`).
 */
async function generateVoteProof({
  secret,
  nullifier,
  pathElements,
  pathIndices,
  root,
  electionId,
  voteCode,
}) {
  const input = {
    secret: secret.toString(), //.toString() perché snarkjs richiede stringhe per numeri grandi (> 2^53-1)
    nullifier: nullifier.toString(),
    pathElements,
    pathIndices,
    root: root.toString(),
    electionId: electionId.toString(),
    candidateId: voteCode.toString(), //nel circuito Circom il campo pubblico si chiama `candidateId`
  };

  const { proof, publicSignals } = await snarkjs.groth16.fullProve(
    input,
    WASM_PATH,
    ZKEY_PATH
  );

  const calldata = await snarkjs.groth16.exportSolidityCallData(proof, publicSignals);
  const [pA, pB, pC, pubSignals] = JSON.parse(`[${calldata}]`);

  return {
    pA,
    pB,
    pC,
    nullifierHash: BigInt(pubSignals[0]),
    pubSignals,
  };
}

describe("FairVote (Multi-Elezione - ZK-SNARK Groth16 + Merkle Tree)", function () {
  let poseidon;
  let hash2;

  before(async function () {
    poseidon = await buildPoseidon("bn128");
    hash2 = (a, b) => poseidon.F.toObject(poseidon([a, b]));
  });

  after(async function () {
    // Termina il worker web di ffjavascript/circomlibjs così Mocha esce subito senza restare appeso
    await globalThis.curve_bn128?.terminate?.();
  });

  async function deployFairVoteFixture() {
    const [owner, proxyBackend, otherAccount] = await ethers.getSigners();

    // Esempio realistico con UUID proveniente dal backend FastAPI/PostgreSQL
    const election1Id = uuidToUint256("13b694f2-af68-452b-86bd-ba053e9dc775");
    const election2Id = uuidToUint256("42fce37f-bf4e-4cb9-9862-32aa5201cefd");

    // 2 elettori autorizzati con segreti generati lato client
    const voter1 = { secret: 111111n, nullifier: 222222n };
    const voter2 = { secret: 333333n, nullifier: 444444n };

    const commitment1 = hash2(voter1.secret, voter1.nullifier);
    const commitment2 = hash2(voter2.secret, voter2.nullifier);

    const tree = buildMerkleTree(poseidon, [commitment1, commitment2]);

    const Verifier = await ethers.getContractFactory("Groth16Verifier");
    const verifier = await Verifier.deploy();

    const FairVote = await ethers.getContractFactory("FairVote");
    const fairVote = await FairVote.deploy(await verifier.getAddress());

    // Il backend registra l'elezione 1 aperta con la root iniziale
    await fairVote.connect(owner).createElection(election1Id, tree.root, true);

    return {
      fairVote,
      verifier,
      owner,
      proxyBackend,
      otherAccount,
      election1Id,
      election2Id,
      tree,
      voter1,
      voter2,
    };
  }

  it("verifica la prova ZK on-chain, conta il voto ed emette VoteCasted", async function () {
    const { fairVote, proxyBackend, election1Id, tree, voter1 } =
      await deployFairVoteFixture();

    const { pathElements, pathIndices } = tree.getProof(0);
    const voteCode = 2n; // es. opzione 2 o codice preferenze
    const { pA, pB, pC, nullifierHash } = await generateVoteProof({
      secret: voter1.secret,
      nullifier: voter1.nullifier,
      pathElements,
      pathIndices,
      root: tree.root,
      electionId: election1Id,
      voteCode,
    });

    await expect(
      fairVote.connect(proxyBackend).castVote(election1Id, pA, pB, pC, nullifierHash, voteCode)
    )
      .to.emit(fairVote, "VoteCasted")
      .withArgs(election1Id, nullifierHash, voteCode);

    expect(await fairVote.getVotes(election1Id, voteCode)).to.equal(1n);
    expect(await fairVote.usedNullifiers(election1Id, nullifierHash)).to.equal(true);

    const [codes, counts] = await fairVote.getElectionResults(election1Id);
    expect(codes).to.deep.equal([voteCode]);
    expect(counts).to.deep.equal([1n]);
  });

  it("permette allo stesso elettore di votare in elezioni diverse con nullifierHash diversi", async function () {
    const { fairVote, owner, proxyBackend, election1Id, election2Id, tree, voter1 } =
      await deployFairVoteFixture();

    await fairVote.connect(owner).createElection(election2Id, tree.root, true);

    const { pathElements, pathIndices } = tree.getProof(0);
    const voteE1 = await generateVoteProof({
      secret: voter1.secret,
      nullifier: voter1.nullifier,
      pathElements,
      pathIndices,
      root: tree.root,
      electionId: election1Id,
      voteCode: 101n,
    });

    const voteE2 = await generateVoteProof({
      secret: voter1.secret,
      nullifier: voter1.nullifier,
      pathElements,
      pathIndices,
      root: tree.root,
      electionId: election2Id,
      voteCode: 205n,
    });

    expect(voteE1.nullifierHash).to.not.equal(voteE2.nullifierHash);

    await fairVote.connect(proxyBackend).castVote(
      election1Id, voteE1.pA, voteE1.pB, voteE1.pC, voteE1.nullifierHash, 101n
    );
    await fairVote.connect(proxyBackend).castVote(
      election2Id, voteE2.pA, voteE2.pB, voteE2.pC, voteE2.nullifierHash, 205n
    );

    expect(await fairVote.getVotes(election1Id, 101n)).to.equal(1n);
    expect(await fairVote.getVotes(election2Id, 205n)).to.equal(1n);
  });

  it("blocca il doppio voto sullo stesso nullifierHash nella stessa elezione", async function () {
    const { fairVote, proxyBackend, election1Id, tree, voter1 } =
      await deployFairVoteFixture();

    const { pathElements, pathIndices } = tree.getProof(0);
    const vote1 = await generateVoteProof({
      secret: voter1.secret,
      nullifier: voter1.nullifier,
      pathElements,
      pathIndices,
      root: tree.root,
      electionId: election1Id,
      voteCode: 1n,
    });

    await fairVote
      .connect(proxyBackend)
      .castVote(election1Id, vote1.pA, vote1.pB, vote1.pC, vote1.nullifierHash, 1n);

    await expect(
      fairVote
        .connect(proxyBackend)
        .castVote(election1Id, vote1.pA, vote1.pB, vote1.pC, vote1.nullifierHash, 1n)
    ).to.be.revertedWith("Nullifier already used");
  });

  it("rifiuta una prova se il Proxy prova a cambiare voteCode in transito", async function () {
    const { fairVote, proxyBackend, election1Id, tree, voter2 } =
      await deployFairVoteFixture();

    const { pathElements, pathIndices } = tree.getProof(1);
    const vote = await generateVoteProof({
      secret: voter2.secret,
      nullifier: voter2.nullifier,
      pathElements,
      pathIndices,
      root: tree.root,
      electionId: election1Id,
      voteCode: 1n,
    });

    await expect(
      fairVote
        .connect(proxyBackend)
        .castVote(election1Id, vote.pA, vote.pB, vote.pC, vote.nullifierHash, 3n)
    ).to.be.revertedWith("Invalid ZK proof");

    expect(await fairVote.getVotes(election1Id, 1n)).to.equal(0n);
    expect(await fairVote.getVotes(election1Id, 3n)).to.equal(0n);
  });

  it("rifiuta voti se merkleRoot cambia, l'elezione non esiste o è chiusa", async function () {
    const { fairVote, owner, otherAccount, election1Id, election2Id, tree, voter1 } =
      await deployFairVoteFixture();

    const { pathElements, pathIndices } = tree.getProof(0);
    const vote = await generateVoteProof({
      secret: voter1.secret,
      nullifier: voter1.nullifier,
      pathElements,
      pathIndices,
      root: tree.root,
      electionId: election1Id,
      voteCode: 1n,
    });

    await expect(
      fairVote.connect(otherAccount).setMerkleRoot(election1Id, 123456n)
    ).to.be.revertedWith("Only owner");

    await expect(
      fairVote.castVote(election2Id, vote.pA, vote.pB, vote.pC, vote.nullifierHash, 1n)
    ).to.be.revertedWith("Election does not exist");

    await fairVote.connect(owner).setMerkleRoot(election1Id, 999999n);
    await expect(
      fairVote.castVote(election1Id, vote.pA, vote.pB, vote.pC, vote.nullifierHash, 1n)
    ).to.be.revertedWith("Invalid ZK proof");

    await fairVote.connect(owner).setVotingOpen(election1Id, false);
    await expect(
      fairVote.castVote(election1Id, vote.pA, vote.pB, vote.pC, vote.nullifierHash, 1n)
    ).to.be.revertedWith("Voting is closed");
  });
});

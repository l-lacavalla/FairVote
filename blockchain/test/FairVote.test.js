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
//puntano a due file (vote.wasm e vote_final.zkey) generati da circom e snarks madonna verticale 
const WASM_PATH = path.resolve(__dirname, "../circuits/build/vote_js/vote.wasm"); //calcola i valori intermedi del circuito, il witness 
const ZKEY_PATH = path.resolve(__dirname, "../circuits/build/vote_final.zkey"); //contiene la chiave pubblica e privata per generare e verificare le prove zk-SNARK Groth16 (chiave del trusted setup)

const TREE_LEVELS = 4; //uguale a quello in circom sennò hai due alberi di altezze diverse (problema di prima )

/**
 * Costruisce un Merkle Tree binario di profondità `TREE_LEVELS` usando Poseidon(2)
 * e restituisce la root + la funzione per estrarre la Merkle proof di una foglia.
 */
function buildMerkleTree(poseidon, leaves) {
  const F = poseidon.F; //definisce il campo finito su cui opera Poseidon hash, (bn128), come un array di byte, scomodo
  const hash2 = (left, right) => F.toObject(poseidon([left, right]));//converte l'output di Poseidon in un BigInt, così da poterlo usare come foglia o nodo dell'albero

  const maxLeaves = 2 ** TREE_LEVELS; //numero massimo di foglie dell'albero, 2^4 = 16
  const paddedLeaves = [...leaves]; //copia le foglie fornite in un nuovo array, così da non modificare l'array originale
  while (paddedLeaves.length < maxLeaves) {
    paddedLeaves.push(0n); //se le foglie fornite sono meno di 16, aggiunge foglie nulle (0n) fino a raggiungere 16 foglie
  }

  const layers = [paddedLeaves];//array di array con le 16 foglie iniziali
  for (let level = 0; level < TREE_LEVELS; level++) { //per ogni foglia nel livello attuale
    const current = layers[level]; //prende l'array al livello 'levels' (prima iterazione levels=0 quindi tutte le 16 foglie)
    const next = []; //prepara il next level array 
    for (let i = 0; i < current.length; i += 2) { //per ogni foglia nel current
      next.push(hash2(current[i], current[i + 1]));//hash a coppie (i+=2) e push nell'array next, così da ottenere 8 nodi al livello successivo nella prima iterazione, poi 4, poi 2 e infine 1 (la root)
    }
    layers.push(next);
  }

  const root = layers[TREE_LEVELS][0];//senza [0] sarebbe un array di un solo elemento, non il valore della root

  function getProof(leafIndex) { //leafIndex è l'indice della foglia per cui vogliamo generare la proof, può essere 0 o 1 (voter1 o voter2) oppure 2-15 (foglie nulle)
    const pathElements = [];
    const pathIndices = [];
    let idx = leafIndex;

    for (let level = 0; level < TREE_LEVELS; level++) {
      const isRightNode = idx % 2;
      const siblingIdx = isRightNode ? idx - 1 : idx + 1;
      pathElements.push(layers[level][siblingIdx].toString());//inserisce allo stesso livello l'hash del nodo fratello della foglia corrente, trasformato in stringa come richiesto da snarkjs      
      pathIndices.push(isRightNode);//e qui mette 1 (destra) o 0 (sinistra) a seconda della posizione della foglia che stiamo analizzando
      idx = Math.floor(idx / 2);//passa al livello successivo, prendendo il nodo genitore della foglia corrente (indice diviso 2, arrotondato per difetto)
    }

    return { pathElements, pathIndices };
  }

  return { root, getProof };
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
  candidateId,
}) {
  const input = {
    //i nomi degli input corrispondono 1 a 1 a quelli definiti nel circuiti
    secret: secret.toString(),//anche qui .toString() perché snarkjs non accetta BigInt come input, e i valori eccedono il limite di numero in js (2^53-1)
    nullifier: nullifier.toString(),
    pathElements,
    pathIndices,
    root: root.toString(),
    electionId: electionId.toString(),
    candidateId: candidateId.toString(),
  };

  //snarkjs.groth16.fullProve genera la prova zk-SNARK Groth16 e restituisce la prova e i segnali pubblici (pubSignals) che devono essere verificati on-chain. 
  //la prova, in sostanza, è un oggetto contenente tre elementi (pA, pB, pC)
  const { proof, publicSignals } = await snarkjs.groth16.fullProve(
    input,
    WASM_PATH,
    ZKEY_PATH
  );

  //snarkjs.groth16.exportSolidityCallData converte la prova e i segnali pubblici in un formato compatibile con Solidity (esadecimale)
  //che può essere passato come argomento alla funzione del contratto smart che verifica la prova.
  const calldata = await snarkjs.groth16.exportSolidityCallData(proof, publicSignals);
  //calldata è una stringa che contiene i valori di pA, pB, pC e pubSignals separati da virgole e racchiusi tra parentesi quadre.
  
  //per ottenere i valori separati, possiamo usare JSON.parse per convertire la stringa in un array di valori.
  const [pA, pB, pC, pubSignals] = JSON.parse(`[${calldata}]`);

  return {
    pA,
    pB,
    pC,
    nullifierHash: BigInt(pubSignals[0]),
    pubSignals,
  };
}

describe("FairVote (PoC - ZK-SNARK Groth16 + Merkle Tree)", function () {
  let poseidon;
  let hash2;

  before(async function () {
    poseidon = await buildPoseidon("bn128");
    hash2 = (a, b) => poseidon.F.toObject(poseidon([a, b]));
  });

  async function deployFairVoteFixture() {
    const [owner, proxyBackend, otherAccount] = await ethers.getSigners();
    const electionId = 2026n;
    const candidateNames = ["Lista A", "Lista B", "Scheda Bianca"];

    // 2 elettori autorizzati con segreti generati lato client
    const voter1 = { secret: 111111n, nullifier: 222222n };
    const voter2 = { secret: 333333n, nullifier: 444444n };

    const commitment1 = hash2(voter1.secret, voter1.nullifier);
    const commitment2 = hash2(voter2.secret, voter2.nullifier);

    const tree = buildMerkleTree(poseidon, [commitment1, commitment2]);

    const Verifier = await ethers.getContractFactory("Groth16Verifier");
    const verifier = await Verifier.deploy();

    const FairVote = await ethers.getContractFactory("FairVote");
    const fairVote = await FairVote.deploy(
      await verifier.getAddress(),
      electionId,
      tree.root,
      candidateNames
    );

    return {
      fairVote,
      verifier,
      owner,
      proxyBackend,
      otherAccount,
      electionId,
      tree,
      voter1,
      voter2,
    };
  }

  it("verifica la prova ZK on-chain, conta il voto ed emette VoteCasted", async function () {
    const { fairVote, proxyBackend, electionId, tree, voter1 } =
      await deployFairVoteFixture();

    const { pathElements, pathIndices } = tree.getProof(0);
    const { pA, pB, pC, nullifierHash } = await generateVoteProof({
      secret: voter1.secret,
      nullifier: voter1.nullifier,
      pathElements,
      pathIndices,
      root: tree.root,
      electionId,
      candidateId: 2n,
    });

    await expect(
      fairVote.connect(proxyBackend).castVote(pA, pB, pC, nullifierHash, 2n)
    )
      .to.emit(fairVote, "VoteCasted")
      .withArgs(nullifierHash, 2n);

    expect(await fairVote.getVotes(2)).to.equal(1n);
    expect(await fairVote.usedNullifiers(nullifierHash)).to.equal(true);
  });

  it("blocca il doppio voto sullo stesso nullifierHash", async function () {
    const { fairVote, proxyBackend, electionId, tree, voter1 } =
      await deployFairVoteFixture();

    const { pathElements, pathIndices } = tree.getProof(0);
    const vote1 = await generateVoteProof({
      secret: voter1.secret,
      nullifier: voter1.nullifier,
      pathElements,
      pathIndices,
      root: tree.root,
      electionId,
      candidateId: 1n,
    });

    await fairVote
      .connect(proxyBackend)
      .castVote(vote1.pA, vote1.pB, vote1.pC, vote1.nullifierHash, 1n);

    await expect(
      fairVote
        .connect(proxyBackend)
        .castVote(vote1.pA, vote1.pB, vote1.pC, vote1.nullifierHash, 1n)
    ).to.be.revertedWith("Nullifier already used");
  });

  it("rifiuta una prova se il Proxy prova a cambiare candidateId in transito", async function () {
    const { fairVote, proxyBackend, electionId, tree, voter2 } =
      await deployFairVoteFixture();

    const { pathElements, pathIndices } = tree.getProof(1);
    // L'elettore genera la prova per il candidato 1
    const vote = await generateVoteProof({
      secret: voter2.secret,
      nullifier: voter2.nullifier,
      pathElements,
      pathIndices,
      root: tree.root,
      electionId,
      candidateId: 1n,
    });

    // Un attaccante/Proxy compromesso tenta di inviare la stessa prova per il candidato 3
    await expect(
      fairVote
        .connect(proxyBackend)
        .castVote(vote.pA, vote.pB, vote.pC, vote.nullifierHash, 3n)
    ).to.be.revertedWith("Invalid ZK proof");

    expect(await fairVote.getVotes(1)).to.equal(0n);
    expect(await fairVote.getVotes(3)).to.equal(0n);
  });

  it("rifiuta voti se la merkleRoot non corrisponde o la votazione è chiusa", async function () {
    const { fairVote, owner, otherAccount, electionId, tree, voter1 } =
      await deployFairVoteFixture();

    const { pathElements, pathIndices } = tree.getProof(0);
    const vote = await generateVoteProof({
      secret: voter1.secret,
      nullifier: voter1.nullifier,
      pathElements,
      pathIndices,
      root: tree.root,
      electionId,
      candidateId: 1n,
    });

    await expect(
      fairVote.connect(otherAccount).setMerkleRoot(123456n)
    ).to.be.revertedWith("Only owner");

    // Cambiando la merkleRoot on-chain, la vecchia prova non è più valida per la nuova root
    await fairVote.connect(owner).setMerkleRoot(999999n);
    await expect(
      fairVote.castVote(vote.pA, vote.pB, vote.pC, vote.nullifierHash, 1n)
    ).to.be.revertedWith("Invalid ZK proof");

    await fairVote.connect(owner).setVotingOpen(false);
    await expect(
      fairVote.castVote(vote.pA, vote.pB, vote.pC, vote.nullifierHash, 1n)
    ).to.be.revertedWith("Voting is closed");
  });
});

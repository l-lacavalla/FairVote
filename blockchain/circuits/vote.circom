pragma circom 2.0.0;

include "../node_modules/circomlib/circuits/poseidon.circom";
include "../node_modules/circomlib/circuits/switcher.circom";

/**
 * Verifica che una foglia (commitment) appartenga a un Merkle Tree binario
 * di profondità `levels` ricostruendo la root con hash Poseidon(2).
 */
template MerkleTreeChecker(levels) {
    signal input leaf;
    signal input root;
    signal input pathElements[levels];
    signal input pathIndices[levels];

    //istanzia due array: uno di switcher e uno di hashers, dimensione 'levels'
    //i componenti sono istanze di template pre compilati (Switcher e Poseidon)
    component switchers[levels];
    component hashers[levels];

    //array di segnali per memorizzare gli hash dei nodi lungo il percorso dalla foglia alla radice
    //dimensione è lvls+1 perché include livello 0 (foglia), livello "levels" (radice)
    signal hashes[levels + 1];

    //e infatti constraint sul primo hash è che deve essere uguale alla foglia (commitment)
    hashes[0] <== leaf;

    for (var i = 0; i < levels; i++) {
        // Vincolo binario: pathIndices[i] può essere solo 0 oppure 1
        //nota che è scritto come x(x-1)===0, quindi se x=0 o x=1, il vincolo è soddisfatto, mai altrimenti.
        pathIndices[i] * (pathIndices[i] - 1) === 0;

        //crea un componente, istanzia switcher per il livello i
        switchers[i] = Switcher();
        
        //collega tre ingressi al microcomponente appena creato
        switchers[i].L <== hashes[i]; //left child
        switchers[i].R <== pathElements[i]; //right child
        switchers[i].sel <== pathIndices[i]; //indice che indica se il nodo corrente è a sx (0) o a dx (1)
        //se sel==0, lascia così, altrimenti scambia L e R 

        //istanzia il compoenente hashers[i] per calcolare l'hash del nodo corrente
        hashers[i] = Poseidon(2); //2 input

        //collega gli ingressi del componente hashers[i] agli output del componente switcher 
        //(le foglie figlie del nodo corrente)
        hashers[i].inputs[0] <== switchers[i].outL;
        hashers[i].inputs[1] <== switchers[i].outR;

        //collega l'output (hash delle foglie figlie) all'entrata dell'array per il livello superiore
        hashes[i + 1] <== hashers[i].out;
    }

    // Vincolo finale: la root calcolata deve essere uguale alla root pubblica fornita
    root === hashes[levels];
}

/**
 * Circuito FairVote:
 * - Dimostra la conoscenza di (secret, nullifier) tali che
 *   commitment = Poseidon(secret, nullifier) sia nel Merkle Tree di radice `root`
 * - Calcola nullifierHash = Poseidon(nullifier, electionId) per evitare doppio voto
 * - Vincola `candidateId` alla prova per impedirne la manomissione in transito
 */
template FairVote(levels) {
    //Allò di base tutti gli input sono privati, quelli pubblici sono dichiarati
    //tali nel main component (public [root, electionId, candidateId])


    // Input privati (restano solo sul dispositivo dell'elettore)
    //secret e nullifier sono numeri casuali segreti generati dall'elettore
    signal input secret;
    signal input nullifier;
    signal input pathElements[levels];
    signal input pathIndices[levels];

    // Input pubblici (verificati on-chain dallo Smart Contract)
    signal input root;
    signal input electionId;
    signal input candidateId;

    // Output pubblico - in circom sono tutti pubblici gli output
    signal output nullifierHash;

    // 1. Calcolo del commitment: Poseidon(secret, nullifier)
    component commitmentHasher = Poseidon(2);
    commitmentHasher.inputs[0] <== secret;
    commitmentHasher.inputs[1] <== nullifier;

    // 2. Verifica di appartenenza al Merkle Tree
    component tree = MerkleTreeChecker(levels);
    //la foglia sarà uguale al commitment calcolato
    tree.leaf <== commitmentHasher.out;
    //la root è quella pubblica
    tree.root <== root;
    
    for (var i = 0; i < levels; i++) {
        tree.pathElements[i] <== pathElements[i];
        tree.pathIndices[i] <== pathIndices[i];
    }

    // 3. Calcolo del nullifierHash legato all'electionId
    component nullifierHasher = Poseidon(2);
    nullifierHasher.inputs[0] <== nullifier;
    //leghiamo anche electionId per generare un hash sempre diverso per ogni elezione, 
    //così da evitare che un malintenzionato possa incrociare i nullifierHash di elezioni diverse 
    //per risalire all'identità dell'elettore
    nullifierHasher.inputs[1] <== electionId;
    
    nullifierHash <== nullifierHasher.out;

    // 4. Vincolo su candidateId (evita che il Proxy o terzi alterino la scelta)
    signal candidateSquare;
    //Con Groth16, un input pubblico che entra nel circuito e non è soggetto a vincoli matematici non lineari è considerato
    //slegato dalla prova, quindi anche sostituendo candidateId con un altro valore (tipo 3) la prova sarebbe ancora valida.
    //Per evitare ciò, vincoliamo candidateId al suo quadrato, è un vincolo fittizio.
    candidateSquare <== candidateId * candidateId;
}

// Profondità 4 per la PoC (fino a 2^4 = 16 elettori; in produzione es. 20)
component main {public [root, electionId, candidateId]} = FairVote(4);

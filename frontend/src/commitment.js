import {poseidon2} from "poseidon-lite"

function randomField(){
    const bytes = crypto.getRandomValues(new Uint8Array(31));
    return BigInt("0x" + Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join(""));
}

// commitment = Poseidon(Nullifier, Secret)
export function getCommitment() {
    let secrets = JSON.parse(localStorage.getItem("voterSecrets"));

    if (!secrets) {
        // Genero Nullifier e Secret
        secrets = {nullifier: randomField().toString(), secret: randomField().toString()};
        localStorage.setItem("voterSecrets", JSON.stringify(secrets))
    }

    const commitment = poseidon2([BigInt(secrets.nullifier), BigInt(secrets.secret)])

    return commitment
}
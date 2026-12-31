import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import hre from "hardhat";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

async function main() {
  const connection = await hre.network.getOrCreate();
  const { ethers } = connection;
  const [deployer] = await ethers.getSigners();

  console.log("Deploying contracts with account:", deployer.address);

  // 1. Deploy del Verifier Groth16 generato da SnarkJS
  //Verifier.sol è Groth16Verifier.sol rinominato per chiarezza, ma mantiene la stessa logica di verifica dei proof ZK.
  //questa rinomina è automatica in fase di deploy, quindi non è necessario modificare il nome del file sorgente.
  const verifier = await ethers.deployContract("Groth16Verifier");
  // Attende il completamento del deploy prima di procedere
  await verifier.waitForDeployment();
  // Ottiene l'indirizzo del contratto Verifier appena deployato
  const verifierAddress = await verifier.getAddress();
  console.log("Groth16Verifier deployed to:", verifierAddress);

  // 2. Deploy del contratto principale FairVote collegato al Verifier
  const fairVote = await ethers.deployContract("FairVote", [verifierAddress]);
  await fairVote.waitForDeployment();
  //ora 3 indirizzi sono disponibili: deployer.address, verifierAddress, fairVoteAddress, ne rimangono 17 vuote per il deploy di altre elezio
  const fairVoteAddress = await fairVote.getAddress();
  console.log("FairVote deployed to:", fairVoteAddress);

  // 3. Esporta indirizzo e ABI in deployed.json per l'integrazione con backend (web3.py)
  //L'ABI (Application Binary Interface) è un'interfaccia che descrive come interagire con il contratto smart, inclusi i metodi disponibili e i tipi di dati. Viene generata automaticamente da Hardhat durante la compilazione del contratto e viene salvata in un file JSON. Questo file ABI è essenziale per consentire al backend di comunicare correttamente con il contratto smart, poiché fornisce le informazioni necessarie per invocare le funzioni del contratto e interpretare i dati restituiti.
  const fairVoteArtifact = await hre.artifacts.readArtifact("FairVote");
  const deploymentInfo = {
    network: connection.networkName,
    deployer: deployer.address,
    verifierAddress,
    fairVoteAddress,
    abi: fairVoteArtifact.abi,
  };

  const outPath = process.env.DEPLOYED_PATH
    ? path.resolve(process.env.DEPLOYED_PATH)
    : path.resolve(__dirname, "../deployed.json");
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, JSON.stringify(deploymentInfo, null, 2));
  console.log("Deployment info saved to:", outPath);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});

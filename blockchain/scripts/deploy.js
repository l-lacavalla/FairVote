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
  const verifier = await ethers.deployContract("Groth16Verifier");
  await verifier.waitForDeployment();
  const verifierAddress = await verifier.getAddress();
  console.log("Groth16Verifier deployed to:", verifierAddress);

  // 2. Deploy del contratto principale FairVote collegato al Verifier
  const fairVote = await ethers.deployContract("FairVote", [verifierAddress]);
  await fairVote.waitForDeployment();
  const fairVoteAddress = await fairVote.getAddress();
  console.log("FairVote deployed to:", fairVoteAddress);

  // 3. Esporta indirizzo e ABI in deployed.json per l'integrazione con backend (web3.py)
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

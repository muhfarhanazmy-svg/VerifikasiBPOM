const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  const [deployer] = await hre.ethers.getSigners();
  const network = await hre.ethers.provider.getNetwork();
  const chainId = Number(network.chainId);

  console.log("=================================================");
  console.log(`Jaringan      : ${hre.network.name}`);
  console.log(`Chain ID      : ${chainId}`);
  console.log(`Deployer      : ${deployer.address}`);
  console.log("=================================================");

  const ContractFactory =
    await hre.ethers.getContractFactory("SertifikasiProduk");
  const contract = await ContractFactory.deploy();
  await contract.waitForDeployment();

  const contractAddress = await contract.getAddress();
  const deploymentTx = contract.deploymentTransaction();
  const contractVersion = await contract.versiKontrak();

  console.log("Deployment berhasil!");
  console.log("Alamat kontrak:", contractAddress);
  console.log("Versi kontrak:", contractVersion);

  const deploymentData = {
    contractName: "SertifikasiProduk",
    contractVersion,
    address: contractAddress,
    network: hre.network.name,
    chainId,
    deployer: deployer.address,
    transactionHash: deploymentTx ? deploymentTx.hash : null,
    deployedAt: new Date().toISOString(),
  };

  const root = path.join(__dirname, "..");
  const deploymentsDir = path.join(root, "deployments");
  fs.mkdirSync(deploymentsDir, { recursive: true });

  // deployment.json hanya untuk jaringan lokal agar tidak menimpa alamat
  // localhost saat deploy ke testnet.
  if (chainId === 31337) {
    fs.writeFileSync(
      path.join(root, "deployment.json"),
      JSON.stringify(deploymentData, null, 2)
    );
    console.log("Alamat disimpan ke deployment.json");
  }

  fs.writeFileSync(
    path.join(deploymentsDir, `chain-${chainId}.json`),
    JSON.stringify(deploymentData, null, 2)
  );

  console.log(`Alamat disimpan ke deployments/chain-${chainId}.json`);

  if (chainId !== 31337) {
    console.log("");
    console.log("Langkah berikutnya:");
    console.log("1. Salin alamat kontrak ke Streamlit Secrets (CONTRACT_ADDRESS).");
    console.log("2. Atur role BPOM/Produsen dari halaman Pengaturan.");
    console.log("3. Opsional verifikasi kontrak:");
    console.log(
      `   npx hardhat verify --network ${hre.network.name} ${contractAddress}`
    );
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

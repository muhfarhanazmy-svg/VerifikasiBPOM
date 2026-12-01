require("@nomicfoundation/hardhat-toolbox");
require("dotenv").config();

const SEPOLIA_RPC_URL =
  process.env.SEPOLIA_RPC_URL || "https://ethereum-sepolia-rpc.publicnode.com";

// Jangan pernah memakai private key mainnet di proyek ini.
// Isi SEPOLIA_PRIVATE_KEY di file .env (jangan di-commit).
const SEPOLIA_PRIVATE_KEY = process.env.SEPOLIA_PRIVATE_KEY || "";
const akunSepolia = SEPOLIA_PRIVATE_KEY ? [SEPOLIA_PRIVATE_KEY] : [];

module.exports = {
  solidity: {
    version: "0.8.28",
    settings: {
      evmVersion: "cancun",
      optimizer: {
        enabled: true,
        runs: 200,
      },
    },
  },

  networks: {
    hardhat: {},

    localhost: {
      url: "http://127.0.0.1:8545",
      chainId: 31337,
    },

    sepolia: {
      url: SEPOLIA_RPC_URL,
      accounts: akunSepolia,
      chainId: 11155111,
    },
  },

  etherscan: {
    // Opsional, hanya diperlukan untuk `npx hardhat verify`.
    apiKey: process.env.ETHERSCAN_API_KEY || "",
  },
};

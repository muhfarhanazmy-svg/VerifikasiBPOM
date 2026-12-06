require("@nomicfoundation/hardhat-toolbox");
require("dotenv").config({ override: true });

// ==========================================
// ENVIRONMENT CONFIGURATION
// ==========================================

const SEPOLIA_RPC_URL =
  process.env.SEPOLIA_RPC_URL ||
  "https://ethereum-sepolia-rpc.publicnode.com";

const SEPOLIA_PRIVATE_KEY = (
  process.env.SEPOLIA_PRIVATE_KEY || ""
).trim();

const ETHERSCAN_API_KEY =
  process.env.ETHERSCAN_API_KEY || "";

// ==========================================
// PRIVATE KEY VALIDATION
// ==========================================

if (
  SEPOLIA_PRIVATE_KEY &&
  !/^0x[0-9a-fA-F]{64}$/.test(SEPOLIA_PRIVATE_KEY)
) {
  throw new Error(
    "Format SEPOLIA_PRIVATE_KEY tidak valid. " +
    "Pastikan private key terdiri dari 64 karakter hexadecimal dengan awalan 0x."
  );
}

// ==========================================
// HARDHAT CONFIGURATION
// ==========================================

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
    // Local Hardhat Network
    hardhat: {
      allowUnlimitedContractSize: true,
    },

    // Localhost Network
    localhost: {
      url: "http://127.0.0.1:8545",
      chainId: 31337,
    },

    // Ethereum Sepolia Testnet
    sepolia: {
      url: SEPOLIA_RPC_URL,
      accounts: SEPOLIA_PRIVATE_KEY
        ? [SEPOLIA_PRIVATE_KEY]
        : [],
      chainId: 11155111,
    },
  },

  // ========================================
  // ETHERSCAN CONFIGURATION
  // ========================================

  etherscan: {
    apiKey: ETHERSCAN_API_KEY,
  },
};
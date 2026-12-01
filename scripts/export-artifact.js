// Menyalin ABI + bytecode hasil compile Hardhat ke build/SertifikasiProduk.json.
// File ini WAJIB di-commit agar Streamlit Community Cloud bisa menjalankan
// Mode Demo tanpa perlu Node.js/Hardhat di server.

const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const artifactPath = path.join(
  root,
  "artifacts",
  "contracts",
  "Verifikasi.sol",
  "SertifikasiProduk.json"
);
const buildInfoDir = path.join(root, "artifacts", "build-info");
const outputDir = path.join(root, "build");
const outputPath = path.join(outputDir, "SertifikasiProduk.json");

if (!fs.existsSync(artifactPath)) {
  console.error(
    "Artefak tidak ditemukan. Jalankan `npx hardhat compile` terlebih dahulu."
  );
  process.exit(1);
}

const artifact = JSON.parse(fs.readFileSync(artifactPath, "utf8"));

function cariVersiCompiler() {
  if (!fs.existsSync(buildInfoDir)) return "unknown";
  const files = fs
    .readdirSync(buildInfoDir)
    .filter((file) => file.endsWith(".json"));

  for (const file of files) {
    try {
      const info = JSON.parse(
        fs.readFileSync(path.join(buildInfoDir, file), "utf8")
      );
      const kontrak = info?.output?.contracts?.["contracts/Verifikasi.sol"];
      if (kontrak?.SertifikasiProduk) {
        return info.solcLongVersion || info.solcVersion || "unknown";
      }
    } catch {
      // lewati build-info yang rusak
    }
  }
  return "unknown";
}

const compiler = cariVersiCompiler();

const output = {
  contractName: artifact.contractName,
  sourceName: artifact.sourceName,
  compiler,
  generatedAt: new Date().toISOString(),
  abi: artifact.abi,
  bytecode: artifact.bytecode,
  deployedBytecode: artifact.deployedBytecode,
};

fs.mkdirSync(outputDir, { recursive: true });
fs.writeFileSync(outputPath, JSON.stringify(output, null, 2));

const size = fs.statSync(outputPath).size;
console.log(`Artefak diekspor ke ${path.relative(root, outputPath)}`);
console.log(`Kompiler: ${compiler}`);
console.log(`Ukuran file: ${(size / 1024).toFixed(1)} KB`);
console.log(`Bytecode: ${(output.bytecode.length - 2) / 2} byte`);
console.log(
  `Deployed bytecode: ${(output.deployedBytecode.length - 2) / 2} byte`
);

// Mengisi data contoh ke jaringan lokal (localhost/Hardhat).
// Jalankan setelah deploy: npm run seed:local
//
// Akun Hardhat:
//   #0 Admin, #1 BPOM, #2 Produsen

const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

function bacaAlamat() {
  const root = path.join(__dirname, "..");
  const kandidat = [
    path.join(root, "deployment.json"),
    path.join(root, "deployments", "chain-31337.json"),
  ];

  for (const file of kandidat) {
    if (!fs.existsSync(file)) continue;
    const data = JSON.parse(fs.readFileSync(file, "utf8"));
    if (data.address) return data.address;
  }
  throw new Error(
    "Alamat kontrak tidak ditemukan. Jalankan `npm run deploy:local` dulu."
  );
}

async function main() {
  const signers = await hre.ethers.getSigners();
  if (signers.length < 3) {
    throw new Error("Butuh minimal 3 akun Hardhat.");
  }

  const [admin, bpom, produsen] = signers;
  const address = bacaAlamat();
  const kontrak = await hre.ethers.getContractAt(
    "SertifikasiProduk",
    address
  );

  console.log("Menyiapkan role...");
  if ((await kontrak.bpom()) !== bpom.address) {
    await (await kontrak.connect(admin).setBPOM(bpom.address)).wait();
  }
  if (!(await kontrak.produsen(produsen.address))) {
    await (
      await kontrak.connect(admin).setProdusen(produsen.address, true)
    ).wait();
  }

  const data = [
    {
      batch: "DEMO-001",
      nama: "Paracetamol 500 mg",
      produksi: "2026-01-10",
      kadaluarsa: "2028-01-10",
      nomorBPOM: "MD 123456789012",
      terima: true,
    },
    {
      batch: "DEMO-002",
      nama: "Sirup Batuk Herbal",
      produksi: "2026-02-01",
      kadaluarsa: "2027-02-01",
      nomorBPOM: "",
      terima: null,
    },
    {
      batch: "DEMO-003",
      nama: "Vitamin C 1000 mg",
      produksi: "2025-12-01",
      kadaluarsa: "2026-12-01",
      nomorBPOM: "",
      terima: false,
    },
  ];

  console.log("Mendaftarkan produk contoh...");
  for (const item of data) {
    const produk = await kontrak
      .lihatProduk(item.batch)
      .catch(() => null);

    if (produk) {
      console.log(`  = ${item.batch} sudah ada, dilewati`);
      continue;
    }

    await (
      await kontrak
        .connect(produsen)
        .tambahProduk(
          item.batch,
          item.nama,
          item.produksi,
          item.kadaluarsa
        )
    ).wait();
    console.log(`  + ${item.batch} didaftarkan`);

    if (item.terima === true) {
      await (
        await kontrak
          .connect(bpom)
          .verifikasiBPOM(
            item.batch,
            true,
            item.nomorBPOM,
            "Jakarta"
          )
      ).wait();
      console.log(`  + ${item.batch} diverifikasi BPOM`);
    } else if (item.terima === false) {
      await (
        await kontrak
          .connect(bpom)
          .verifikasiBPOM(item.batch, false, "", "Jakarta")
      ).wait();
      console.log(`  + ${item.batch} ditolak BPOM`);
    }
  }

  console.log("");
  console.log("Selesai. Data contoh siap dipakai di Streamlit.");
  console.log(`Admin      : ${admin.address}`);
  console.log(`BPOM       : ${bpom.address}`);
  console.log(`Produsen   : ${produsen.address}`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

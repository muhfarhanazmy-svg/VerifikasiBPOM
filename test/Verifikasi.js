const { ethers } = require("hardhat");
const { loadFixture } = require("@nomicfoundation/hardhat-toolbox/network-helpers");
const { expect } = require("chai");

const BATCH = "BATCH-001";
const NAMA = "Sirup Batuk Herbal";
const PRODUKSI = "2026-01-01";
const KADALUARSA = "2027-01-01";
const NOMOR_BPOM = "MD 123456789012";
const LOKASI = "Jakarta";

async function deployFixture() {
  const [admin, bpom, produsen, distributor, lain] =
    await ethers.getSigners();

  const Factory = await ethers.getContractFactory("SertifikasiProduk");
  const kontrak = await Factory.deploy();
  await kontrak.waitForDeployment();

  await kontrak.connect(admin).setBPOM(bpom.address);
  await kontrak.connect(admin).setProdusen(produsen.address, true);
  await kontrak.connect(admin).setDistributor(distributor.address, true);

  return { kontrak, admin, bpom, produsen, distributor, lain };
}

async function produkTerdaftarFixture() {
  const ctx = await deployFixture();
  await ctx.kontrak
    .connect(ctx.produsen)
    .tambahProduk(BATCH, NAMA, PRODUKSI, KADALUARSA);
  return ctx;
}

async function produkTerverifikasiFixture() {
  const ctx = await produkTerdaftarFixture();
  await ctx.kontrak
    .connect(ctx.bpom)
    .verifikasiBPOM(BATCH, true, NOMOR_BPOM, LOKASI);
  return ctx;
}

describe("SertifikasiProduk", function () {
  describe("Deployment", function () {
    it("menetapkan deployer sebagai admin", async function () {
      const { kontrak, admin } = await loadFixture(deployFixture);
      expect(await kontrak.admin()).to.equal(admin.address);
    });

    it("memakai nama dan simbol NFT yang benar", async function () {
      const { kontrak } = await loadFixture(deployFixture);
      expect(await kontrak.name()).to.equal("Sertifikat Produk");
      expect(await kontrak.symbol()).to.equal("BPOM");
    });

    it("mulai tanpa produk", async function () {
      const { kontrak } = await loadFixture(deployFixture);
      expect(await kontrak.jumlahBatch()).to.equal(0);
      expect(await kontrak.semuaBatchId()).to.deep.equal([]);
    });

    it("tidak mengizinkan alamat nol menjadi BPOM", async function () {
      const { kontrak, admin } = await loadFixture(deployFixture);
      await expect(
        kontrak.connect(admin).setBPOM(ethers.ZeroAddress)
      ).to.be.revertedWith("Alamat BPOM tidak valid");
    });

    it("tidak mengizinkan admin menjadi BPOM", async function () {
      const { kontrak, admin } = await loadFixture(deployFixture);
      await expect(
        kontrak.connect(admin).setBPOM(admin.address)
      ).to.be.revertedWith("Admin bukan BPOM");
    });
  });

  describe("Manajemen role", function () {
    it("hanya admin yang bisa mengatur role", async function () {
      const { kontrak, lain } = await loadFixture(deployFixture);
      await expect(
        kontrak.connect(lain).setBPOM(lain.address)
      ).to.be.revertedWith("Hanya admin");
      await expect(
        kontrak.connect(lain).setProdusen(lain.address, true)
      ).to.be.revertedWith("Hanya admin");
      await expect(
        kontrak.connect(lain).setDistributor(lain.address, true)
      ).to.be.revertedWith("Hanya admin");
    });

    it("mengaktifkan dan menonaktifkan produsen", async function () {
      const { kontrak, admin, produsen } = await loadFixture(deployFixture);
      expect(await kontrak.produsen(produsen.address)).to.equal(true);

      await expect(
        kontrak.connect(admin).setProdusen(produsen.address, false)
      )
        .to.emit(kontrak, "RoleDiatur")
        .withArgs("Produsen", produsen.address, false);

      expect(await kontrak.produsen(produsen.address)).to.equal(false);
    });

    it("mengaktifkan dan menonaktifkan distributor", async function () {
      const { kontrak, admin, distributor } =
        await loadFixture(deployFixture);
      expect(await kontrak.distributor(distributor.address)).to.equal(true);

      await expect(
        kontrak.connect(admin).setDistributor(distributor.address, false)
      )
        .to.emit(kontrak, "RoleDiatur")
        .withArgs("Distributor", distributor.address, false);

      expect(await kontrak.distributor(distributor.address)).to.equal(false);
    });

    it("mengganti BPOM dan menolak BPOM lama", async function () {
      const { kontrak, admin, bpom, lain } =
        await loadFixture(deployFixture);
      await kontrak.connect(admin).setBPOM(lain.address);

      expect(await kontrak.bpom()).to.equal(lain.address);
      await expect(
        kontrak
          .connect(bpom)
          .verifikasiBPOM(BATCH, true, NOMOR_BPOM, LOKASI)
      ).to.be.revertedWith("Hanya BPOM");
    });
  });

  describe("Pendaftaran produk", function () {
    it("produsen dapat mendaftarkan produk", async function () {
      const { kontrak, produsen } = await loadFixture(deployFixture);

      await expect(
        kontrak
          .connect(produsen)
          .tambahProduk(BATCH, NAMA, PRODUKSI, KADALUARSA)
      )
        .to.emit(kontrak, "ProdukDidaftarkan")
        .withArgs(BATCH, NAMA, produsen.address);

      expect(await kontrak.jumlahBatch()).to.equal(1);
      expect(await kontrak.semuaBatchId()).to.deep.equal([BATCH]);

      const produk = await kontrak.lihatProduk(BATCH);
      expect(produk.namaProduk).to.equal(NAMA);
      expect(produk.nomorBPOM).to.equal("");
      expect(produk.alamatProdusen).to.equal(produsen.address);
      expect(produk.statusBPOM).to.equal(0);
      expect(produk.statusDistribusi).to.equal(0);
      expect(produk.terdaftar).to.equal(true);
    });

    it("menolak pendaftaran dari non-produsen", async function () {
      const { kontrak, lain } = await loadFixture(deployFixture);
      await expect(
        kontrak
          .connect(lain)
          .tambahProduk(BATCH, NAMA, PRODUKSI, KADALUARSA)
      ).to.be.revertedWith("Bukan produsen");
    });

    it("menolak produsen yang dinonaktifkan", async function () {
      const { kontrak, admin, produsen } = await loadFixture(deployFixture);
      await kontrak.connect(admin).setProdusen(produsen.address, false);
      await expect(
        kontrak
          .connect(produsen)
          .tambahProduk(BATCH, NAMA, PRODUKSI, KADALUARSA)
      ).to.be.revertedWith("Bukan produsen");
    });

    it("menolak batch duplikat", async function () {
      const { kontrak, produsen } = await loadFixture(produkTerdaftarFixture);
      await expect(
        kontrak
          .connect(produsen)
          .tambahProduk(BATCH, "Produk Lain", PRODUKSI, KADALUARSA)
      ).to.be.revertedWith("Batch sudah terdaftar");
    });

    it("menolak batch atau nama kosong", async function () {
      const { kontrak, produsen } = await loadFixture(deployFixture);
      await expect(
        kontrak.connect(produsen).tambahProduk("", NAMA, PRODUKSI, KADALUARSA)
      ).to.be.revertedWith("Batch ID kosong");
      await expect(
        kontrak.connect(produsen).tambahProduk(BATCH, "", PRODUKSI, KADALUARSA)
      ).to.be.revertedWith("Nama produk kosong");
    });

    it("membatasi panjang batch dan nama", async function () {
      const { kontrak, produsen } = await loadFixture(deployFixture);
      await expect(
        kontrak
          .connect(produsen)
          .tambahProduk("B".repeat(51), NAMA, PRODUKSI, KADALUARSA)
      ).to.be.revertedWith("Batch ID maksimal 50 karakter");
      await expect(
        kontrak
          .connect(produsen)
          .tambahProduk(BATCH, "N".repeat(101), PRODUKSI, KADALUARSA)
      ).to.be.revertedWith("Nama produk maksimal 100 karakter");
    });

    it("memvalidasi format tanggal", async function () {
      const { kontrak, produsen } = await loadFixture(deployFixture);
      await expect(
        kontrak
          .connect(produsen)
          .tambahProduk(BATCH, NAMA, "01-01-2026", KADALUARSA)
      ).to.be.revertedWith("Format tanggal YYYY-MM-DD");
      await expect(
        kontrak
          .connect(produsen)
          .tambahProduk(BATCH, NAMA, "2026/01/01", KADALUARSA)
      ).to.be.revertedWith("Format tanggal YYYY-MM-DD");
      await expect(
        kontrak
          .connect(produsen)
          .tambahProduk(BATCH, NAMA, "2026-1a-01", KADALUARSA)
      ).to.be.revertedWith("Tanggal harus berupa angka");
    });

    it("menolak tanggal kalender yang tidak valid", async function () {
      const { kontrak, produsen } = await loadFixture(deployFixture);
      await expect(
        kontrak
          .connect(produsen)
          .tambahProduk(BATCH, NAMA, "2026-02-30", "2027-01-01")
      ).to.be.revertedWith("Hari tidak valid");
      await expect(
        kontrak
          .connect(produsen)
          .tambahProduk(BATCH, NAMA, "2026-13-01", "2027-01-01")
      ).to.be.revertedWith("Bulan tidak valid");
      await expect(
        kontrak
          .connect(produsen)
          .tambahProduk(BATCH, NAMA, "1969-01-01", "2027-01-01")
      ).to.be.revertedWith("Tahun tidak valid");
    });

    it("menerima tanggal kabisat 29 Februari", async function () {
      const { kontrak, produsen } = await loadFixture(deployFixture);
      await expect(
        kontrak
          .connect(produsen)
          .tambahProduk(BATCH, NAMA, "2024-02-29", "2025-02-28")
      ).to.not.be.reverted;
    });

    it("menolak kedaluwarsa sebelum atau sama dengan produksi", async function () {
      const { kontrak, produsen } = await loadFixture(deployFixture);
      await expect(
        kontrak
          .connect(produsen)
          .tambahProduk(BATCH, NAMA, "2026-01-01", "2025-12-31")
      ).to.be.revertedWith("Tanggal kadaluarsa harus setelah produksi");
      await expect(
        kontrak
          .connect(produsen)
          .tambahProduk(BATCH, NAMA, "2026-01-01", "2026-01-01")
      ).to.be.revertedWith("Tanggal kadaluarsa harus setelah produksi");
    });

    it("mencatat riwayat pendaftaran", async function () {
      const { kontrak, produsen } = await loadFixture(produkTerdaftarFixture);
      expect(await kontrak.lihatJumlahRiwayat(BATCH)).to.equal(1);
      const riwayat = await kontrak.lihatRiwayat(BATCH, 0);
      expect(riwayat.aktor).to.equal(produsen.address);
      expect(riwayat.peristiwa).to.equal("Batch didaftarkan oleh produsen");
      expect(riwayat.lokasi).to.equal("Pabrik");
    });
  });

  describe("Verifikasi BPOM", function () {
    it("BPOM dapat menyetujui dan menerbitkan NFT", async function () {
      const { kontrak, bpom, produsen } =
        await loadFixture(produkTerdaftarFixture);

      await expect(
        kontrak
          .connect(bpom)
          .verifikasiBPOM(BATCH, true, NOMOR_BPOM, LOKASI)
      )
        .to.emit(kontrak, "StatusBPOMDiubah")
        .withArgs(BATCH, 1)
        .and.to.emit(kontrak, "SertifikatDiterbitkan")
        .withArgs(BATCH, 1, produsen.address);

      const produk = await kontrak.lihatProduk(BATCH);
      expect(produk.statusBPOM).to.equal(1);
      expect(produk.nomorBPOM).to.equal(NOMOR_BPOM);
      expect(produk.statusDistribusi).to.equal(1);

      expect(await kontrak.tokenBatch(BATCH)).to.equal(1);
      expect(await kontrak.getBatchByToken(1)).to.equal(BATCH);
      expect(await kontrak.ownerOf(1)).to.equal(produsen.address);
      expect(await kontrak.balanceOf(produsen.address)).to.equal(1);
      expect(await kontrak.cekStatusBPOM(BATCH)).to.equal("TERVERIFIKASI");
      expect(await kontrak.cekStatusDistribusi(BATCH)).to.equal(
        "MENUNGGU DISTRIBUTOR"
      );
    });

    it("BPOM dapat menolak produk", async function () {
      const { kontrak, bpom } = await loadFixture(produkTerdaftarFixture);

      await expect(
        kontrak.connect(bpom).verifikasiBPOM(BATCH, false, "", LOKASI)
      )
        .to.emit(kontrak, "StatusBPOMDiubah")
        .withArgs(BATCH, 2);

      const produk = await kontrak.lihatProduk(BATCH);
      expect(produk.statusBPOM).to.equal(2);
      expect(produk.statusDistribusi).to.equal(0);
      expect(await kontrak.tokenBatch(BATCH)).to.equal(0);
      expect(await kontrak.cekStatusBPOM(BATCH)).to.equal("DITOLAK");
    });

    it("hanya BPOM yang dapat memverifikasi", async function () {
      const { kontrak, produsen } =
        await loadFixture(produkTerdaftarFixture);
      await expect(
        kontrak
          .connect(produsen)
          .verifikasiBPOM(BATCH, true, NOMOR_BPOM, LOKASI)
      ).to.be.revertedWith("Hanya BPOM");
    });

    it("menolak verifikasi tanpa nomor BPOM", async function () {
      const { kontrak, bpom } = await loadFixture(produkTerdaftarFixture);
      await expect(
        kontrak.connect(bpom).verifikasiBPOM(BATCH, true, "", LOKASI)
      ).to.be.revertedWith("Nomor BPOM wajib diisi");
    });

    it("menolak verifikasi tanpa lokasi", async function () {
      const { kontrak, bpom } = await loadFixture(produkTerdaftarFixture);
      await expect(
        kontrak.connect(bpom).verifikasiBPOM(BATCH, true, NOMOR_BPOM, "")
      ).to.be.revertedWith("Lokasi verifikasi kosong");
    });

    it("menolak verifikasi batch yang tidak ada", async function () {
      const { kontrak, bpom } = await loadFixture(deployFixture);
      await expect(
        kontrak
          .connect(bpom)
          .verifikasiBPOM("TIDAK-ADA", true, NOMOR_BPOM, LOKASI)
      ).to.be.revertedWith("Batch tidak ditemukan");
    });

    it("tidak bisa memverifikasi dua kali", async function () {
      const { kontrak, bpom } =
        await loadFixture(produkTerverifikasiFixture);
      await expect(
        kontrak
          .connect(bpom)
          .verifikasiBPOM(BATCH, true, NOMOR_BPOM, LOKASI)
      ).to.be.revertedWith("Batch sudah diputuskan");
    });

    it("mencatat riwayat verifikasi", async function () {
      const { kontrak, bpom } =
        await loadFixture(produkTerverifikasiFixture);
      expect(await kontrak.lihatJumlahRiwayat(BATCH)).to.equal(2);
      const riwayat = await kontrak.lihatRiwayat(BATCH, 1);
      expect(riwayat.aktor).to.equal(bpom.address);
      expect(riwayat.peristiwa).to.equal("Batch terverifikasi BPOM");
      expect(riwayat.lokasi).to.equal(LOKASI);
    });
  });

  describe("Distribusi", function () {
    it("distributor dapat menerima batch terverifikasi", async function () {
      const { kontrak, distributor } =
        await loadFixture(produkTerverifikasiFixture);

      await expect(
        kontrak
          .connect(distributor)
          .terimaDistributor(BATCH, "Gudang Jakarta")
      )
        .to.emit(kontrak, "DistribusiDiperbarui")
        .withArgs(BATCH, 2, distributor.address);

      const produk = await kontrak.lihatProduk(BATCH);
      expect(produk.statusDistribusi).to.equal(2);
      expect(await kontrak.cekStatusDistribusi(BATCH)).to.equal("SELESAI");
    });

    it("hanya distributor yang dapat menerima", async function () {
      const { kontrak, produsen } =
        await loadFixture(produkTerverifikasiFixture);
      await expect(
        kontrak
          .connect(produsen)
          .terimaDistributor(BATCH, "Gudang Jakarta")
      ).to.be.revertedWith("Bukan distributor");
    });

    it("menolak batch yang belum terverifikasi", async function () {
      const { kontrak, distributor } =
        await loadFixture(produkTerdaftarFixture);
      await expect(
        kontrak
          .connect(distributor)
          .terimaDistributor(BATCH, "Gudang Jakarta")
      ).to.be.revertedWith("Batch belum terverifikasi");
    });

    it("menolak batch yang sudah diterima", async function () {
      const { kontrak, distributor } =
        await loadFixture(produkTerverifikasiFixture);
      await kontrak
        .connect(distributor)
        .terimaDistributor(BATCH, "Gudang Jakarta");

      await expect(
        kontrak
          .connect(distributor)
          .terimaDistributor(BATCH, "Gudang Bandung")
      ).to.be.revertedWith("Bukan giliran distributor");
    });

    it("menolak lokasi kosong", async function () {
      const { kontrak, distributor } =
        await loadFixture(produkTerverifikasiFixture);
      await expect(
        kontrak.connect(distributor).terimaDistributor(BATCH, "")
      ).to.be.revertedWith("Lokasi distribusi kosong");
    });

    it("mencatat riwayat distribusi", async function () {
      const { kontrak, distributor } =
        await loadFixture(produkTerverifikasiFixture);
      await kontrak
        .connect(distributor)
        .terimaDistributor(BATCH, "Gudang Jakarta");

      expect(await kontrak.lihatJumlahRiwayat(BATCH)).to.equal(3);
      const riwayat = await kontrak.lihatRiwayat(BATCH, 2);
      expect(riwayat.aktor).to.equal(distributor.address);
      expect(riwayat.peristiwa).to.equal("Batch diterima distributor");
      expect(riwayat.lokasi).to.equal("Gudang Jakarta");
    });
  });

  describe("Fungsi baca", function () {
    it("mengembalikan data produk yang benar", async function () {
      const { kontrak } = await loadFixture(produkTerverifikasiFixture);
      const produk = await kontrak.lihatProduk(BATCH);
      expect(produk.namaProduk).to.equal(NAMA);
      expect(produk.nomorBPOM).to.equal(NOMOR_BPOM);
      expect(produk.tanggalProduksi).to.equal(PRODUKSI);
      expect(produk.tanggalKadaluarsa).to.equal(KADALUARSA);
    });

    it("revert untuk batch yang tidak ada", async function () {
      const { kontrak } = await loadFixture(deployFixture);
      await expect(kontrak.lihatProduk("TIDAK-ADA")).to.be.revertedWith(
        "Batch tidak ditemukan"
      );
      await expect(
        kontrak.lihatJumlahRiwayat("TIDAK-ADA")
      ).to.be.revertedWith("Batch tidak ditemukan");
      await expect(
        kontrak.lihatRiwayat("TIDAK-ADA", 0)
      ).to.be.revertedWith("Batch tidak ditemukan");
    });

    it("revert untuk indeks riwayat yang tidak valid", async function () {
      const { kontrak } = await loadFixture(produkTerdaftarFixture);
      await expect(kontrak.lihatRiwayat(BATCH, 99)).to.be.revertedWith(
        "Indeks tidak valid"
      );
    });

    it("revert untuk token yang tidak ada", async function () {
      const { kontrak } = await loadFixture(deployFixture);
      await expect(kontrak.getBatchByToken(1)).to.be.revertedWith(
        "NFT tidak ditemukan"
      );
    });
  });
});

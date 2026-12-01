// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

contract SertifikasiProduk is ERC721, ReentrancyGuard {

    // =====================================================
    // 1. ROLE DAN AKSES
    // =====================================================

    // Admin tidak pernah berubah setelah deploy.
    address public immutable admin;
    address public bpom;

    mapping(address => bool) public produsen;
    mapping(address => bool) public distributor;

    modifier onlyAdmin() {
        require(msg.sender == admin, "Hanya admin");
        _;
    }

    modifier onlyBPOM() {
        require(msg.sender == bpom, "Hanya BPOM");
        _;
    }

    modifier onlyProdusen() {
        require(produsen[msg.sender], "Bukan produsen");
        _;
    }

    modifier onlyDistributor() {
        require(distributor[msg.sender], "Bukan distributor");
        _;
    }

    // =====================================================
    // 2. STATUS DAN STRUKTUR DATA
    // =====================================================

    enum StatusBPOM {
        BELUM_DIVERIFIKASI,
        TERVERIFIKASI,
        DITOLAK
    }

    enum StatusDistribusi {
        BELUM_DIMULAI,
        MENUNGGU_DISTRIBUTOR,
        SELESAI
    }

    struct Produk {
        string namaProduk;
        string nomorBPOM;
        string tanggalProduksi;
        string tanggalKadaluarsa;
        address alamatProdusen;
        StatusBPOM statusBPOM;
        StatusDistribusi statusDistribusi;
        bool terdaftar;
    }

    struct Riwayat {
        address aktor;
        string peristiwa;
        string lokasi;
        uint256 timestamp;
    }

    mapping(string => Produk) private daftarProduk;
    mapping(string => Riwayat[]) private riwayatProduk;

    string[] private daftarBatchId;

    mapping(string => uint256) public tokenBatch;
    mapping(uint256 => string) private batchToken;

    uint256 private nextTokenId = 1;

    // =====================================================
    // 3. EVENT
    // =====================================================

    event RoleDiatur(
        string role,
        address indexed akun,
        bool aktif
    );

    event BPOMDiatur(address indexed akun);

    event ProdukDidaftarkan(
        string indexed batchId,
        string namaProduk,
        address indexed produsen
    );

    event StatusBPOMDiubah(
        string indexed batchId,
        StatusBPOM status
    );

    event SertifikatDiterbitkan(
        string indexed batchId,
        uint256 indexed tokenId,
        address indexed pemilik
    );

    event DistribusiDiperbarui(
        string indexed batchId,
        StatusDistribusi status,
        address indexed aktor
    );

    event RiwayatDicatat(
        string indexed batchId,
        address indexed aktor,
        string peristiwa,
        string lokasi,
        uint256 timestamp
    );

    // =====================================================
    // 4. CONSTRUCTOR
    // =====================================================

    constructor() ERC721("Sertifikat Produk", "BPOM") {
        admin = msg.sender;
    }

    // =====================================================
    // 5. PENGATURAN ROLE OLEH ADMIN
    // =====================================================

    function setBPOM(
        address akun
    ) external onlyAdmin nonReentrant {

        require(akun != address(0), "Alamat BPOM tidak valid");
        require(akun != admin, "Admin bukan BPOM");

        bpom = akun;

        emit BPOMDiatur(akun);
    }

    function setProdusen(
        address akun,
        bool aktif
    ) external onlyAdmin nonReentrant {

        require(akun != address(0), "Alamat tidak valid");
        require(akun != admin, "Admin bukan produsen");

        produsen[akun] = aktif;

        emit RoleDiatur("Produsen", akun, aktif);
    }

    function setDistributor(
        address akun,
        bool aktif
    ) external onlyAdmin nonReentrant {

        require(akun != address(0), "Alamat tidak valid");
        require(akun != admin, "Admin bukan distributor");

        distributor[akun] = aktif;

        emit RoleDiatur("Distributor", akun, aktif);
    }

    // =====================================================
    // 6. PRODUSEN MENDAFTARKAN PRODUK
    // =====================================================

    function tambahProduk(
        string calldata batchId,
        string calldata namaProduk,
        string calldata tanggalProduksi,
        string calldata tanggalKadaluarsa
    ) external onlyProdusen nonReentrant {

        require(bytes(batchId).length > 0, "Batch ID kosong");
        require(bytes(batchId).length <= 50, "Batch ID maksimal 50 karakter");

        require(bytes(namaProduk).length > 0, "Nama produk kosong");
        require(
            bytes(namaProduk).length <= 100,
            "Nama produk maksimal 100 karakter"
        );

        require(
            bytes(tanggalProduksi).length > 0,
            "Tanggal produksi kosong"
        );

        require(
            bytes(tanggalKadaluarsa).length > 0,
            "Tanggal kadaluarsa kosong"
        );

        // Validasi format dan urutan tanggal di on-chain, bukan hanya di UI.
        require(
            _parseTanggal(tanggalKadaluarsa) >
                _parseTanggal(tanggalProduksi),
            "Tanggal kadaluarsa harus setelah produksi"
        );

        require(
            !daftarProduk[batchId].terdaftar,
            "Batch sudah terdaftar"
        );

        daftarProduk[batchId] = Produk({
            namaProduk: namaProduk,
            nomorBPOM: "",
            tanggalProduksi: tanggalProduksi,
            tanggalKadaluarsa: tanggalKadaluarsa,
            alamatProdusen: msg.sender,
            statusBPOM: StatusBPOM.BELUM_DIVERIFIKASI,
            statusDistribusi: StatusDistribusi.BELUM_DIMULAI,
            terdaftar: true
        });

        daftarBatchId.push(batchId);

        _catatRiwayat(
            batchId,
            "Batch didaftarkan oleh produsen",
            "Pabrik"
        );

        emit ProdukDidaftarkan(
            batchId,
            namaProduk,
            msg.sender
        );
    }

    // =====================================================
    // 7. BPOM MEMVERIFIKASI ATAU MENOLAK PRODUK
    // =====================================================

    function verifikasiBPOM(
        string calldata batchId,
        bool diterima,
        string calldata nomorBPOM,
        string calldata lokasi
    ) external onlyBPOM nonReentrant {

        Produk storage p = daftarProduk[batchId];

        require(p.terdaftar, "Batch tidak ditemukan");

        require(
            p.statusBPOM == StatusBPOM.BELUM_DIVERIFIKASI,
            "Batch sudah diputuskan"
        );

        require(bytes(lokasi).length > 0, "Lokasi verifikasi kosong");
        require(
            bytes(lokasi).length <= 100,
            "Lokasi maksimal 100 karakter"
        );

        if (diterima) {

            require(
                bytes(nomorBPOM).length > 0,
                "Nomor BPOM wajib diisi"
            );
            require(
                bytes(nomorBPOM).length <= 50,
                "Nomor BPOM maksimal 50 karakter"
            );

            p.nomorBPOM = nomorBPOM;

            p.statusBPOM = StatusBPOM.TERVERIFIKASI;

            p.statusDistribusi =
                StatusDistribusi.MENUNGGU_DISTRIBUTOR;

            _catatRiwayat(
                batchId,
                "Batch terverifikasi BPOM",
                lokasi
            );

            // State sudah diperbarui sebelum interaksi eksternal.
            _mintSertifikat(batchId, p.alamatProdusen);

        } else {

            p.statusBPOM = StatusBPOM.DITOLAK;

            _catatRiwayat(
                batchId,
                "Batch ditolak BPOM",
                lokasi
            );
        }

        emit StatusBPOMDiubah(batchId, p.statusBPOM);
    }

    // =====================================================
    // 8. MENERBITKAN NFT SERTIFIKAT
    // =====================================================

    function _mintSertifikat(
        string memory batchId,
        address pemilik
    ) internal {

        uint256 tokenId = nextTokenId;

        nextTokenId++;

        tokenBatch[batchId] = tokenId;
        batchToken[tokenId] = batchId;

        // safeMint melakukan callback ke penerima kontrak.
        // Fungsi pemanggil dilindungi nonReentrant.

        _safeMint(pemilik, tokenId);

        emit SertifikatDiterbitkan(
            batchId,
            tokenId,
            pemilik
        );
    }

    // =====================================================
    // 9. DISTRIBUTOR MENERIMA PRODUK
    // =====================================================

    function terimaDistributor(
        string calldata batchId,
        string calldata lokasi
    ) external onlyDistributor nonReentrant {

        Produk storage p = daftarProduk[batchId];

        require(p.terdaftar, "Batch tidak ditemukan");

        require(
            p.statusBPOM == StatusBPOM.TERVERIFIKASI,
            "Batch belum terverifikasi"
        );

        require(
            p.statusDistribusi ==
                StatusDistribusi.MENUNGGU_DISTRIBUTOR,
            "Bukan giliran distributor"
        );

        require(bytes(lokasi).length > 0, "Lokasi distribusi kosong");
        require(
            bytes(lokasi).length <= 100,
            "Lokasi maksimal 100 karakter"
        );

        p.statusDistribusi = StatusDistribusi.SELESAI;

        _catatRiwayat(
            batchId,
            "Batch diterima distributor",
            lokasi
        );

        emit DistribusiDiperbarui(
            batchId,
            p.statusDistribusi,
            msg.sender
        );
    }

    // =====================================================
    // 10. MELIHAT DATA PRODUK
    // =====================================================

    function jumlahBatch()
        external
        view
        returns (uint256)
    {
        return daftarBatchId.length;
    }

    function semuaBatchId()
        external
        view
        returns (string[] memory)
    {
        return daftarBatchId;
    }

    function lihatProduk(
        string calldata batchId
    ) external view returns (Produk memory) {

        require(
            daftarProduk[batchId].terdaftar,
            "Batch tidak ditemukan"
        );

        return daftarProduk[batchId];
    }

    function lihatJumlahRiwayat(
        string calldata batchId
    ) external view returns (uint256) {

        require(
            daftarProduk[batchId].terdaftar,
            "Batch tidak ditemukan"
        );

        return riwayatProduk[batchId].length;
    }

    function lihatRiwayat(
        string calldata batchId,
        uint256 indeks
    ) external view returns (Riwayat memory) {

        require(
            daftarProduk[batchId].terdaftar,
            "Batch tidak ditemukan"
        );

        require(
            indeks < riwayatProduk[batchId].length,
            "Indeks tidak valid"
        );

        return riwayatProduk[batchId][indeks];
    }

    // =====================================================
    // 11. CEK STATUS BPOM
    // =====================================================

    function cekStatusBPOM(
        string calldata batchId
    ) external view returns (string memory) {

        require(
            daftarProduk[batchId].terdaftar,
            "Batch tidak ditemukan"
        );

        StatusBPOM status = daftarProduk[batchId].statusBPOM;

        if (status == StatusBPOM.BELUM_DIVERIFIKASI) {
            return "BELUM DIVERIFIKASI";

        } else if (status == StatusBPOM.TERVERIFIKASI) {
            return "TERVERIFIKASI";

        } else {
            return "DITOLAK";
        }
    }

    // =====================================================
    // 12. CEK STATUS DISTRIBUSI
    // =====================================================

    function cekStatusDistribusi(
        string calldata batchId
    ) external view returns (string memory) {

        require(
            daftarProduk[batchId].terdaftar,
            "Batch tidak ditemukan"
        );

        StatusDistribusi status =
            daftarProduk[batchId].statusDistribusi;

        if (status == StatusDistribusi.BELUM_DIMULAI) {
            return "BELUM DIMULAI";

        } else if (
            status == StatusDistribusi.MENUNGGU_DISTRIBUTOR
        ) {
            return "MENUNGGU DISTRIBUTOR";

        } else {
            return "SELESAI";
        }
    }

    // =====================================================
    // 13. MENCARI BATCH DARI TOKEN ID
    // =====================================================

    function getBatchByToken(
        uint256 tokenId
    ) external view returns (string memory) {

        require(
            tokenId > 0 && tokenId < nextTokenId,
            "NFT tidak ditemukan"
        );

        return batchToken[tokenId];
    }

    // =====================================================
    // 14. VALIDASI TANGGAL (FORMAT YYYY-MM-DD)
    // =====================================================

    function _parseTanggal(
        string calldata tanggal
    ) internal pure returns (uint256) {

        bytes calldata b = bytes(tanggal);

        require(b.length == 10, "Format tanggal YYYY-MM-DD");
        require(
            b[4] == bytes1(0x2d) && b[7] == bytes1(0x2d),
            "Format tanggal YYYY-MM-DD"
        );

        uint256 tahun = _angka(b, 0, 4);
        uint256 bulan = _angka(b, 5, 2);
        uint256 hari = _angka(b, 8, 2);

        require(tahun >= 1970, "Tahun tidak valid");
        require(bulan >= 1 && bulan <= 12, "Bulan tidak valid");
        require(
            hari >= 1 && hari <= _hariDalamBulan(tahun, bulan),
            "Hari tidak valid"
        );

        return tahun * 10000 + bulan * 100 + hari;
    }

    function _angka(
        bytes calldata b,
        uint256 mulai,
        uint256 panjang
    ) private pure returns (uint256 hasil) {

        for (uint256 i = 0; i < panjang; i++) {
            uint8 digit = uint8(b[mulai + i]);
            require(
                digit >= 48 && digit <= 57,
                "Tanggal harus berupa angka"
            );
            hasil = hasil * 10 + (digit - 48);
        }
    }

    function _hariDalamBulan(
        uint256 tahun,
        uint256 bulan
    ) private pure returns (uint256) {

        if (bulan == 2) {
            return _kabisat(tahun) ? 29 : 28;
        }
        if (
            bulan == 4 ||
            bulan == 6 ||
            bulan == 9 ||
            bulan == 11
        ) {
            return 30;
        }
        return 31;
    }

    function _kabisat(uint256 tahun) private pure returns (bool) {
        return
            (tahun % 4 == 0 && tahun % 100 != 0) ||
            tahun % 400 == 0;
    }

    // =====================================================
    // 15. MENCATAT RIWAYAT PRODUK
    // =====================================================

    function _catatRiwayat(
        string memory batchId,
        string memory peristiwa,
        string memory lokasi
    ) internal {

        riwayatProduk[batchId].push(
            Riwayat({
                aktor: msg.sender,
                peristiwa: peristiwa,
                lokasi: lokasi,
                timestamp: block.timestamp
            })
        );

        emit RiwayatDicatat(
            batchId,
            msg.sender,
            peristiwa,
            lokasi,
            block.timestamp
        );
    }
}
"""Rendering tests for the HTML pages owned by Person B (frontend).

Covers the contract page list and the CSR vs SSR comparison: the same markup
ships for both pages, but only the SSR page carries the seeded tool names in
its initial HTML.
"""

from __future__ import annotations

import pytest

PAGES = [
    "/",
    "/alat",
    "/alat/1",
    "/peminjaman",
    "/monitoring",
    "/logs",
    "/csr",
    "/ssr",
]

NAMA_ALAT_BENIH = "Laptop ASUS VivoBook 14"


@pytest.mark.parametrize("path", PAGES)
def test_halaman_kontrak_mengembalikan_200(client, path):
    response = client.get(path)
    assert response.status_code == 200, f"{path} -> {response.status_code}"


def test_ssr_memuat_nama_alat_yang_di_seed(client):
    html = client.get("/ssr").text
    assert NAMA_ALAT_BENIH in html


def test_csr_belum_memuat_nama_alat_yang_di_seed(client):
    html = client.get("/csr").text
    assert NAMA_ALAT_BENIH not in html


def test_csr_dan_ssr_memakai_kerangka_markup_sama(client):
    csr = client.get("/csr").text
    ssr = client.get("/ssr").text
    for penanda in ('id="katalog-tbody"', 'id="katalog-tpl"', 'id="katalog-memuat"'):
        assert penanda in csr
        assert penanda in ssr


def test_csr_kosong_saat_awal_dan_ssr_terisi(client):
    csr = client.get("/csr").text
    ssr = client.get("/ssr").text
    assert "baris-alat" not in csr.split('id="katalog-tbody"')[1].split("</tbody>")[0]
    assert "baris-alat" in ssr.split('id="katalog-tbody"')[1].split("</tbody>")[0]

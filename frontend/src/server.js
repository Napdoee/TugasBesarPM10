'use strict';

const path = require('path');
const dotenv = require('dotenv');
dotenv.config({ path: path.join(__dirname, '..', '.env') });
dotenv.config({ path: path.join(__dirname, '..', '..', '.env') });

const express = require('express');
const cookieParser = require('cookie-parser');

const app = express();
const HOST = (process.env.FRONTEND_HOST || process.env.HOST || '0.0.0.0').trim();
const PORT = Number(process.env.PORT || process.env.FRONTEND_PORT || 3000);
const DEFAULT_BACKEND_HOST = (process.env.APP_HOST || '127.0.0.1').trim();
const DEFAULT_BACKEND_PORT = (process.env.APP_PORT || '8000').trim();
const BACKEND_URL = (
  process.env.BACKEND_URL || `http://${DEFAULT_BACKEND_HOST}:${DEFAULT_BACKEND_PORT}`
)
  .trim()
  .replace(/\/+$/, '');
const PUBLIC_WS_URL = (process.env.PUBLIC_WS_URL || '').trim();
const COOKIE_NAME = 'lab_token';
const COOKIE_SECURE =
  process.env.COOKIE_SECURE === 'true' || process.env.NODE_ENV === 'production';
const TOKEN_MAX_AGE_MS = 8 * 60 * 60 * 1000;
const PUBLIC_DIR = path.join(__dirname, '..', 'public');
const VIEWS_DIR = path.join(__dirname, '..', 'views');
const COOKIE_CLEAR_OPTIONS = {
  httpOnly: true,
  sameSite: 'lax',
  secure: COOKIE_SECURE,
  path: '/',
};

app.disable('x-powered-by');
app.set('view engine', 'ejs');
app.set('views', VIEWS_DIR);

app.use((req, res, next) => {
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('X-Frame-Options', 'DENY');
  res.setHeader('Referrer-Policy', 'same-origin');
  res.setHeader(
    'Content-Security-Policy',
    "default-src 'self'; img-src 'self' data: http: https:; style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; connect-src 'self' ws: wss:;"
  );
  next();
});

app.use(
  express.static(PUBLIC_DIR, {
    maxAge: process.env.NODE_ENV === 'production' ? '7d' : 0,
  })
);
app.use(cookieParser());

function wrap(fn) {
  return (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);
}

function apiErrorMessage(data, fallback) {
  if (!data) return fallback;
  if (typeof data.detail === 'string' && data.detail) return data.detail;
  if (Array.isArray(data.detail) && data.detail.length > 0) {
    return data.detail.map((item) => item.msg || 'Data tidak valid').join('; ');
  }
  return fallback;
}

function localToday() {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function safeNext(raw) {
  if (typeof raw !== 'string' || !raw.startsWith('/') || raw.startsWith('//')) {
    return '/ssr';
  }
  return raw;
}

function parseId(raw) {
  const value = Number(raw);
  return Number.isInteger(value) && value > 0 ? value : null;
}

function redirectWithMessage(res, targetPath, key, text) {
  const params = new URLSearchParams();
  if (text) params.set(key, text);
  const query = params.toString();
  res.redirect(303, query ? `${targetPath}?${query}` : targetPath);
}

function wsUrlFor(token) {
  let base = PUBLIC_WS_URL || `${BACKEND_URL.replace(/^http/, 'ws')}/ws`;
  const [withoutQuery] = base.split('?');
  if (!/\/ws$/.test(withoutQuery.replace(/\/+$/, ''))) {
    base = withoutQuery.replace(/\/+$/, '') + '/ws';
  } else {
    base = withoutQuery;
  }
  return `${base}?token=${encodeURIComponent(token)}`;
}

async function apiFetch(token, apiPath, options = {}) {
  const { method = 'GET', body } = options;
  const headers = { accept: 'application/json' };
  if (token) headers.authorization = `Bearer ${token}`;
  let payload;
  if (body !== undefined) {
    headers['content-type'] = 'application/json';
    payload = JSON.stringify(body);
  }
  try {
    const response = await fetch(`${BACKEND_URL}${apiPath}`, {
      method,
      headers,
      body: payload,
    });
    const text = await response.text();
    let data = null;
    if (text) {
      try {
        data = JSON.parse(text);
      } catch {
        data = null;
      }
    }
    return { ok: response.ok, status: response.status, data };
  } catch (err) {
    return {
      ok: false,
      status: 502,
      data: { detail: 'Server backend tidak dapat dihubungi.' },
    };
  }
}

/* ---------------------------------------------------- API proxy (cookies) */

app.use(
  '/api',
  express.raw({ type: '*/*', limit: '1mb' }),
  wrap(async (req, res) => {
    const token = req.cookies[COOKIE_NAME];
    if (!token) {
      res.status(401).json({ detail: 'Token autentikasi diperlukan.' });
      return;
    }
    try {
      const headers = {
        authorization: `Bearer ${token}`,
        accept: req.headers.accept || 'application/json',
      };
      if (req.headers['content-type']) {
        headers['content-type'] = req.headers['content-type'];
      }
      let body;
      if (
        !['GET', 'HEAD'].includes(req.method) &&
        Buffer.isBuffer(req.body) &&
        req.body.length > 0
      ) {
        body = req.body;
      }
      const upstream = await fetch(`${BACKEND_URL}${req.originalUrl}`, {
        method: req.method,
        headers,
        body,
      });
      const contentType = upstream.headers.get('content-type');
      if (contentType) res.setHeader('content-type', contentType);
      const buffer = Buffer.from(await upstream.arrayBuffer());
      res.status(upstream.status).send(buffer);
    } catch (err) {
      res.status(502).json({ detail: 'Server backend tidak dapat dihubungi.' });
    }
  })
);

app.use(express.urlencoded({ extended: false }));

/* ------------------------------------------------------------ view locals */

function formatDateTime(value) {
  if (!value) return '-';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return new Intl.DateTimeFormat('id-ID', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date);
}

function statusClass(status) {
  const map = {
    menunggu: 'badge badge-menunggu',
    disetujui: 'badge badge-disetujui',
    ditolak: 'badge badge-ditolak',
    dikembalikan: 'badge badge-dikembalikan',
  };
  return map[status] || 'badge';
}

function kondisiClass(kondisi) {
  const map = {
    baik: 'badge badge-disetujui',
    rusak: 'badge badge-menunggu',
    error: 'badge badge-ditolak',
  };
  return map[kondisi] || 'badge';
}

function feedbackStatusClass(status) {
  return status === 'ditangani'
    ? 'badge badge-disetujui'
    : 'badge badge-menunggu';
}

function stockPercent(item) {
  const total = Number(item.stok_total) || 0;
  const available = Number(item.stok_tersedia) || 0;
  if (total <= 0) return 0;
  return Math.max(0, Math.min(100, Math.round((available * 100) / total)));
}

function stockTone(item) {
  const total = Number(item.stok_total) || 0;
  const available = Number(item.stok_tersedia) || 0;
  if (available === 0) return 'bg-red-600';
  if (total > 0 && available * 5 <= total) return 'bg-amber-600';
  return 'bg-accent';
}

function stockLabel(item) {
  const total = Number(item.stok_total) || 0;
  const available = Number(item.stok_tersedia) || 0;
  if (available === 0) return 'Habis';
  if (total > 0 && available * 5 <= total) return 'Menipis';
  return 'Tersedia';
}

function stockBadgeClass(item) {
  const total = Number(item.stok_total) || 0;
  const available = Number(item.stok_tersedia) || 0;
  if (available === 0) return 'badge badge-ditolak';
  if (total > 0 && available * 5 <= total) return 'badge badge-menunggu';
  return 'badge badge-disetujui';
}

function roleLabel(user) {
  if (!user) return '';
  return user.role === 'admin' ? 'Admin' : `Kelas ${user.nama_kelas}`;
}

app.use((req, res, next) => {
  res.locals.path = req.path;
  res.locals.message =
    typeof req.query.pesan === 'string' && req.query.pesan
      ? req.query.pesan
      : null;
  res.locals.error =
    typeof req.query.galat === 'string' && req.query.galat
      ? req.query.galat
      : null;
  res.locals.user = null;
  res.locals.token = null;
  res.locals.pageScript = null;
  res.locals.pendingLoanCount = 0;
  res.locals.formatDateTime = formatDateTime;
  res.locals.statusClass = statusClass;
  res.locals.kondisiClass = kondisiClass;
  res.locals.feedbackStatusClass = feedbackStatusClass;
  res.locals.stockPercent = stockPercent;
  res.locals.stockTone = stockTone;
  res.locals.stockLabel = stockLabel;
  res.locals.stockBadgeClass = stockBadgeClass;
  res.locals.roleLabel = roleLabel;
  res.locals.today = localToday();
  next();
});

/* ------------------------------------------------------------- health check */

app.get(
  '/healthz',
  wrap(async (req, res) => {
    let backend = 'error';
    try {
      const response = await fetch(`${BACKEND_URL}/health`);
      backend = response.ok ? 'ok' : 'error';
    } catch {
      backend = 'error';
    }
    res.json({ status: 'ok', backend });
  })
);

/* --------------------------------------------------------------- auth state */

const loadUser = wrap(async (req, res, next) => {
  const token = req.cookies[COOKIE_NAME];
  if (!token) {
    next();
    return;
  }
  const result = await apiFetch(token, '/api/auth/me');
  if (result.ok && result.data && result.data.id) {
    res.locals.user = result.data;
    res.locals.token = token;
    if (result.data.role === 'admin' && (req.method === 'GET' || req.method === 'HEAD')) {
      const loans = await apiFetch(token, '/api/peminjaman');
      if (loans.ok && Array.isArray(loans.data)) {
        res.locals.pendingLoanCount = loans.data.filter(
          (loan) => loan.status === 'menunggu'
        ).length;
      }
    }
  } else if (result.status === 401 || result.status === 403) {
    res.clearCookie(COOKIE_NAME, COOKIE_CLEAR_OPTIONS);
  }
  next();
});

app.use(loadUser);

function requireAuth(req, res, next) {
  if (!res.locals.user) {
    res.redirect(302, `/login?next=${encodeURIComponent(req.originalUrl)}`);
    return;
  }
  next();
}

function requireAdmin(req, res, next) {
  if (!res.locals.user) {
    res.redirect(302, `/login?next=${encodeURIComponent(req.originalUrl)}`);
    return;
  }
  if (res.locals.user.role !== 'admin') {
    renderErrorPage(
      res,
      403,
      'Akses ditolak. Halaman ini hanya dapat dibuka oleh admin.'
    );
    return;
  }
  next();
}

function renderErrorPage(res, status, message) {
  res.status(status).render('error', {
    title: `Galat ${status}`,
    status,
    message,
  });
}

/* ------------------------------------------------------------- data helpers */

async function fetchAlatIndex(token) {
  const result = await apiFetch(token, '/api/alat');
  const list = result.ok && Array.isArray(result.data) ? result.data : [];
  return { list, map: new Map(list.map((item) => [item.id, item])), result };
}

function enrichLoans(loans, alatMap) {
  return loans.map((loan) => {
    const alat = alatMap.get(loan.alat_id);
    return {
      ...loan,
      alat_nama: alat ? alat.nama : `Alat #${loan.alat_id}`,
      gambar_url: alat ? alat.gambar_url : '/images/placeholder.svg',
    };
  });
}

/* ------------------------------------------------------------------ auth */

app.get('/login', (req, res) => {
  if (res.locals.user) {
    res.redirect(302, '/ssr');
    return;
  }
  res.render('login', {
    title: 'Masuk',
    loginError: null,
    username: '',
    nextPath: safeNext(req.query.next),
  });
});

app.post(
  '/login',
  wrap(async (req, res) => {
    const username = String(req.body.username || '').trim();
    const password = String(req.body.password || '');
    const nextPath = safeNext(req.body.next);
    const result = await apiFetch('', '/api/auth/login', {
      method: 'POST',
      body: { username, password },
    });
    if (!result.ok || !result.data || !result.data.token) {
      res.status(result.status === 401 ? 401 : 502).render('login', {
        title: 'Masuk',
        loginError:
          result.status === 401
            ? 'Username atau password salah.'
            : apiErrorMessage(result.data, 'Gagal masuk. Coba lagi.'),
        username,
        nextPath,
      });
      return;
    }
    res.cookie(COOKIE_NAME, result.data.token, {
      httpOnly: true,
      sameSite: 'lax',
      secure: COOKIE_SECURE,
      maxAge: TOKEN_MAX_AGE_MS,
      path: '/',
    });
    res.redirect(303, nextPath);
  })
);

app.post('/logout', (req, res) => {
  res.clearCookie(COOKIE_NAME, COOKIE_CLEAR_OPTIONS);
  res.redirect(303, '/login?pesan=Anda+telah+keluar.');
});

app.get('/', (req, res) => {
  res.redirect(302, res.locals.user ? '/ssr' : '/login');
});

/* ------------------------------------------------------------- SSR & CSR */

app.get(
  '/ssr',
  requireAuth,
  wrap(async (req, res) => {
    const { token, user } = res.locals;
    const isAdmin = user.role === 'admin';
    const [alatRes, loanRes, feedbackRes] = await Promise.all([
      apiFetch(token, '/api/alat'),
      apiFetch(token, isAdmin ? '/api/peminjaman' : '/api/peminjaman/saya'),
      isAdmin ? apiFetch(token, '/api/umpan-balik') : Promise.resolve({ ok: true, data: [] }),
    ]);
    if (!alatRes.ok || !loanRes.ok) {
      renderErrorPage(
        res,
        502,
        apiErrorMessage(
          !alatRes.ok ? alatRes.data : loanRes.data,
          'Gagal memuat data dashboard dari backend.'
        )
      );
      return;
    }
    const alat = Array.isArray(alatRes.data) ? alatRes.data : [];
    const loans = Array.isArray(loanRes.data) ? loanRes.data : [];
    const feedback = Array.isArray(feedbackRes.data) ? feedbackRes.data : [];
    const alatMap = new Map(alat.map((item) => [item.id, item]));
    const enriched = enrichLoans(loans, alatMap);
    const stats = {
      total_alat: alat.length,
      stok_total: alat.reduce((sum, item) => sum + (Number(item.stok_total) || 0), 0),
      stok_tersedia: alat.reduce(
        (sum, item) => sum + (Number(item.stok_tersedia) || 0),
        0
      ),
      dipinjam: alat.reduce(
        (sum, item) =>
          sum +
          ((Number(item.stok_total) || 0) - (Number(item.stok_tersedia) || 0)),
        0
      ),
      menunggu: loans.filter((loan) => loan.status === 'menunggu').length,
      feedback_baru: feedback.filter((item) => item.status === 'baru').length,
      feedback_total: feedback.length,
    };
    res.render('ssr', {
      title: 'Dashboard',
      alat,
      recentLoans: enriched.slice(0, 5),
      recentFeedback: feedback.slice(0, 4),
      stats,
      isAdmin,
    });
  })
);

app.get('/csr', requireAuth, (req, res) => {
  res.render('csr', {
    title: 'Katalog Alat',
    pageScript: '/js/csr.js',
  });
});

/* ------------------------------------------------------------- peminjaman */

app.get(
  '/peminjaman',
  requireAuth,
  wrap(async (req, res) => {
    const { token, user } = res.locals;
    const isAdmin = user.role === 'admin';
    const [loanRes, alatRes] = await Promise.all([
      apiFetch(token, isAdmin ? '/api/peminjaman' : '/api/peminjaman/saya'),
      apiFetch(token, '/api/alat'),
    ]);
    if (!loanRes.ok) {
      renderErrorPage(
        res,
        502,
        apiErrorMessage(loanRes.data, 'Gagal memuat data peminjaman.')
      );
      return;
    }
    const alatList =
      alatRes.ok && Array.isArray(alatRes.data) ? alatRes.data : [];
    const alatMap = new Map(alatList.map((item) => [item.id, item]));
    const loans = enrichLoans(
      Array.isArray(loanRes.data) ? loanRes.data : [],
      alatMap
    );
    res.render('peminjaman', {
      title: isAdmin ? 'Peminjaman' : 'Peminjaman Saya',
      loans,
      isAdmin,
      pageScript: isAdmin ? '/js/pages.js' : null,
    });
  })
);

app.post(
  '/peminjaman/:id/status',
  requireAdmin,
  wrap(async (req, res) => {
    const id = parseId(req.params.id);
    const status = String(req.body.status || '');
    if (!id) {
      redirectWithMessage(res, '/peminjaman', 'galat', 'Peminjaman tidak ditemukan.');
      return;
    }
    const result = await apiFetch(
      res.locals.token,
      `/api/peminjaman/${id}/status`,
      { method: 'PATCH', body: { status } }
    );
    if (!result.ok) {
      redirectWithMessage(
        res,
        '/peminjaman',
        'galat',
        apiErrorMessage(result.data, 'Gagal mengubah status peminjaman.')
      );
      return;
    }
    redirectWithMessage(
      res,
      '/peminjaman',
      'pesan',
      `Status peminjaman #${id} diubah menjadi ${status}.`
    );
  })
);

/* --------------------------------------------------------------- laporan */

app.get(
  '/laporan',
  requireAdmin,
  wrap(async (req, res) => {
    const { token } = res.locals;
    const [loanRes, alatRes] = await Promise.all([
      apiFetch(token, '/api/peminjaman'),
      apiFetch(token, '/api/alat'),
    ]);
    if (!loanRes.ok) {
      renderErrorPage(
        res,
        502,
        apiErrorMessage(loanRes.data, 'Gagal memuat laporan peminjaman.')
      );
      return;
    }
    const alatList =
      alatRes.ok && Array.isArray(alatRes.data) ? alatRes.data : [];
    const alatMap = new Map(alatList.map((item) => [item.id, item]));
    const loans = enrichLoans(
      Array.isArray(loanRes.data) ? loanRes.data : [],
      alatMap
    );
    const ringkasan = {
      total: loans.length,
      menunggu: loans.filter((loan) => loan.status === 'menunggu').length,
      disetujui: loans.filter((loan) => loan.status === 'disetujui').length,
      ditolak: loans.filter((loan) => loan.status === 'ditolak').length,
      dikembalikan: loans.filter((loan) => loan.status === 'dikembalikan').length,
    };
    res.render('laporan', {
      title: 'Laporan & Evaluasi',
      loans,
      ringkasan,
      pageScript: '/js/pages.js',
    });
  })
);

/* ------------------------------------------------------------------- alat */

app.get(
  '/alat',
  requireAdmin,
  wrap(async (req, res) => {
    const { token } = res.locals;
    const result = await apiFetch(token, '/api/alat');
    if (!result.ok) {
      renderErrorPage(
        res,
        502,
        apiErrorMessage(result.data, 'Gagal memuat daftar alat.')
      );
      return;
    }
    res.render('alat', {
      title: 'Kelola Alat',
      alat: Array.isArray(result.data) ? result.data : [],
    });
  })
);

function parseAlatForm(body) {
  const rawStok = String(body.stok_total ?? '').trim();
  const stokNumber = Number(rawStok);
  return {
    payload: {
      nama: String(body.nama ?? '').trim(),
      kategori: String(body.kategori ?? '').trim(),
      stok_total:
        rawStok !== '' && Number.isFinite(stokNumber) ? Math.trunc(stokNumber) : null,
      deskripsi: String(body.deskripsi ?? ''),
      gambar_url: String(body.gambar_url ?? '').trim(),
    },
    rawStok,
  };
}

app.get('/alat/baru', requireAdmin, (req, res) => {
  res.render('alat_form', {
    title: 'Tambah Alat',
    mode: 'create',
    action: '/alat/baru',
    alat: {
      nama: '',
      kategori: '',
      stok_total: 0,
      deskripsi: '',
      gambar_url: '',
    },
  });
});

app.post(
  '/alat/baru',
  requireAdmin,
  wrap(async (req, res) => {
    const { payload, rawStok } = parseAlatForm(req.body);
    const renderForm = (message, statusCode = 422) => {
      res.status(statusCode).render('alat_form', {
        title: 'Tambah Alat',
        mode: 'create',
        action: '/alat/baru',
        alat: { ...payload, stok_total: rawStok },
        error: message,
      });
    };
    if (payload.stok_total === null || payload.stok_total < 0) {
      renderForm('Stok total harus berupa angka bulat 0 atau lebih.');
      return;
    }
    const result = await apiFetch(res.locals.token, '/api/alat', {
      method: 'POST',
      body: payload,
    });
    if (!result.ok) {
      renderForm(apiErrorMessage(result.data, 'Gagal menyimpan alat.'));
      return;
    }
    redirectWithMessage(
      res,
      '/alat',
      'pesan',
      `Alat "${result.data.nama}" berhasil ditambahkan.`
    );
  })
);

app.get(
  '/alat/:id/edit',
  requireAdmin,
  wrap(async (req, res) => {
    const id = parseId(req.params.id);
    if (!id) {
      renderErrorPage(res, 404, 'Alat tidak ditemukan.');
      return;
    }
    const result = await apiFetch(res.locals.token, `/api/alat/${id}`);
    if (result.status === 404) {
      renderErrorPage(res, 404, 'Alat tidak ditemukan.');
      return;
    }
    if (!result.ok) {
      renderErrorPage(res, 502, apiErrorMessage(result.data, 'Gagal memuat alat.'));
      return;
    }
    res.render('alat_form', {
      title: 'Ubah Alat',
      mode: 'edit',
      action: `/alat/${id}/edit`,
      alat: result.data,
    });
  })
);

app.post(
  '/alat/:id/edit',
  requireAdmin,
  wrap(async (req, res) => {
    const id = parseId(req.params.id);
    if (!id) {
      renderErrorPage(res, 404, 'Alat tidak ditemukan.');
      return;
    }
    const { payload, rawStok } = parseAlatForm(req.body);
    const renderForm = (message, statusCode = 422) => {
      res.status(statusCode).render('alat_form', {
        title: 'Ubah Alat',
        mode: 'edit',
        action: `/alat/${id}/edit`,
        alat: { ...payload, id, stok_total: rawStok },
        error: message,
      });
    };
    if (payload.stok_total === null || payload.stok_total < 0) {
      renderForm('Stok total harus berupa angka bulat 0 atau lebih.');
      return;
    }
    const result = await apiFetch(res.locals.token, `/api/alat/${id}`, {
      method: 'PUT',
      body: payload,
    });
    if (result.status === 404) {
      renderErrorPage(res, 404, 'Alat tidak ditemukan.');
      return;
    }
    if (!result.ok) {
      renderForm(apiErrorMessage(result.data, 'Gagal memperbarui alat.'));
      return;
    }
    redirectWithMessage(
      res,
      '/alat',
      'pesan',
      `Alat "${result.data.nama}" berhasil diperbarui.`
    );
  })
);

app.post(
  '/alat/:id/delete',
  requireAdmin,
  wrap(async (req, res) => {
    const id = parseId(req.params.id);
    if (!id) {
      redirectWithMessage(res, '/alat', 'galat', 'Alat tidak ditemukan.');
      return;
    }
    const result = await apiFetch(res.locals.token, `/api/alat/${id}`, {
      method: 'DELETE',
    });
    if (!result.ok) {
      redirectWithMessage(
        res,
        '/alat',
        'galat',
        apiErrorMessage(result.data, 'Gagal menghapus alat.')
      );
      return;
    }
    redirectWithMessage(res, '/alat', 'pesan', `Alat #${id} berhasil dihapus.`);
  })
);

app.get(
  '/alat/:id',
  requireAuth,
  wrap(async (req, res) => {
    const id = parseId(req.params.id);
    if (!id) {
      renderErrorPage(res, 404, 'Alat tidak ditemukan.');
      return;
    }
    const result = await apiFetch(res.locals.token, `/api/alat/${id}`);
    if (result.status === 404) {
      renderErrorPage(res, 404, 'Alat tidak ditemukan.');
      return;
    }
    if (!result.ok) {
      renderErrorPage(res, 502, apiErrorMessage(result.data, 'Gagal memuat alat.'));
      return;
    }
    res.render('alat_detail', {
      title: result.data.nama,
      alat: result.data,
      isAdmin: res.locals.user.role === 'admin',
    });
  })
);

app.post(
  '/alat/:id/pinjam',
  requireAuth,
  wrap(async (req, res) => {
    const id = parseId(req.params.id);
    if (!id) {
      redirectWithMessage(res, '/csr', 'galat', 'Alat tidak ditemukan.');
      return;
    }
    const jamKe = Number(req.body.jam_ke);
    const jumlah = Number(req.body.jumlah);
    const payload = {
      nim: String(req.body.nim || '').trim(),
      nama: String(req.body.nama || '').trim(),
      ruang_lab: String(req.body.ruang_lab || ''),
      tanggal: String(req.body.tanggal || ''),
      jam_ke: Number.isFinite(jamKe) ? Math.trunc(jamKe) : null,
      alat_id: id,
      jumlah: Number.isFinite(jumlah) ? Math.trunc(jumlah) : null,
      keperluan: String(req.body.keperluan || '').trim(),
    };
    const result = await apiFetch(res.locals.token, '/api/peminjaman', {
      method: 'POST',
      body: payload,
    });
    if (!result.ok) {
      redirectWithMessage(
        res,
        `/alat/${id}`,
        'galat',
        apiErrorMessage(result.data, 'Gagal mengajukan peminjaman.')
      );
      return;
    }
    redirectWithMessage(
      res,
      '/peminjaman',
      'pesan',
      `Peminjaman #${result.data.id} berhasil diajukan. Simpan token: ${result.data.token}`
    );
  })
);

app.post(
  '/alat/:id/umpan-balik',
  requireAuth,
  wrap(async (req, res) => {
    const id = parseId(req.params.id);
    if (!id) {
      redirectWithMessage(res, '/csr', 'galat', 'Alat tidak ditemukan.');
      return;
    }
    const payload = {
      alat_id: id,
      kondisi: String(req.body.kondisi || ''),
      pesan: String(req.body.pesan || '').trim(),
    };
    const result = await apiFetch(res.locals.token, '/api/umpan-balik', {
      method: 'POST',
      body: payload,
    });
    if (!result.ok) {
      redirectWithMessage(
        res,
        `/alat/${id}`,
        'galat',
        apiErrorMessage(result.data, 'Gagal mengirim umpan balik.')
      );
      return;
    }
    redirectWithMessage(
      res,
      `/alat/${id}`,
      'pesan',
      'Terima kasih, laporan kondisi barang sudah kami terima.'
    );
  })
);

/* ------------------------------------------------------------ umpan balik */

app.get(
  '/umpan-balik',
  requireAdmin,
  wrap(async (req, res) => {
    const result = await apiFetch(res.locals.token, '/api/umpan-balik');
    if (!result.ok) {
      renderErrorPage(
        res,
        502,
        apiErrorMessage(result.data, 'Gagal memuat umpan balik.')
      );
      return;
    }
    const semua = Array.isArray(result.data) ? result.data : [];
    const filter = ['baru', 'ditangani'].includes(req.query.status)
      ? req.query.status
      : '';
    const daftar = filter
      ? semua.filter((item) => item.status === filter)
      : semua;
    res.render('umpan_balik', {
      title: 'Umpan Balik',
      daftar,
      filter,
      ringkasan: {
        total: semua.length,
        baru: semua.filter((item) => item.status === 'baru').length,
        ditangani: semua.filter((item) => item.status === 'ditangani').length,
      },
    });
  })
);

app.post(
  '/umpan-balik/:id/status',
  requireAdmin,
  wrap(async (req, res) => {
    const id = parseId(req.params.id);
    const status = String(req.body.status || '');
    if (!id || !['baru', 'ditangani'].includes(status)) {
      redirectWithMessage(res, '/umpan-balik', 'galat', 'Aksi tidak valid.');
      return;
    }
    const result = await apiFetch(
      res.locals.token,
      `/api/umpan-balik/${id}/status`,
      { method: 'PATCH', body: { status } }
    );
    if (!result.ok) {
      redirectWithMessage(
        res,
        '/umpan-balik',
        'galat',
        apiErrorMessage(result.data, 'Gagal memperbarui status umpan balik.')
      );
      return;
    }
    redirectWithMessage(
      res,
      '/umpan-balik',
      'pesan',
      `Umpan balik #${id} ditandai ${status}.`
    );
  })
);

/* ------------------------------------------------------------------- akun */

app.get(
  '/akun',
  requireAdmin,
  wrap(async (req, res) => {
    const result = await apiFetch(res.locals.token, '/api/akun');
    if (!result.ok) {
      renderErrorPage(
        res,
        502,
        apiErrorMessage(result.data, 'Gagal memuat daftar akun.')
      );
      return;
    }
    const akun = Array.isArray(result.data) ? result.data : [];
    res.render('akun', {
      title: 'Kelola Akun',
      akun,
      jumlahKelas: akun.filter((item) => item.role === 'kelas').length,
    });
  })
);

app.post(
  '/akun',
  requireAdmin,
  wrap(async (req, res) => {
    const payload = {
      username: String(req.body.username || '').trim(),
      nama_kelas: String(req.body.nama_kelas || '').trim(),
      password: String(req.body.password || ''),
    };
    const result = await apiFetch(res.locals.token, '/api/akun', {
      method: 'POST',
      body: payload,
    });
    if (!result.ok) {
      redirectWithMessage(
        res,
        '/akun',
        'galat',
        apiErrorMessage(result.data, 'Gagal membuat akun kelas.')
      );
      return;
    }
    redirectWithMessage(
      res,
      '/akun',
      'pesan',
      `Akun kelas ${result.data.username} (${result.data.nama_kelas}) berhasil dibuat.`
    );
  })
);

app.post(
  '/akun/:id/password',
  requireAdmin,
  wrap(async (req, res) => {
    const id = parseId(req.params.id);
    if (!id) {
      redirectWithMessage(res, '/akun', 'galat', 'Akun tidak ditemukan.');
      return;
    }
    const result = await apiFetch(
      res.locals.token,
      `/api/akun/${id}/password`,
      {
        method: 'PATCH',
        body: { password: String(req.body.password || '') },
      }
    );
    if (!result.ok) {
      redirectWithMessage(
        res,
        '/akun',
        'galat',
        apiErrorMessage(result.data, 'Gagal mereset password akun.')
      );
      return;
    }
    redirectWithMessage(
      res,
      '/akun',
      'pesan',
      `Password akun ${result.data.username} berhasil direset.`
    );
  })
);

app.post(
  '/akun/:id/delete',
  requireAdmin,
  wrap(async (req, res) => {
    const id = parseId(req.params.id);
    if (!id) {
      redirectWithMessage(res, '/akun', 'galat', 'Akun tidak ditemukan.');
      return;
    }
    const result = await apiFetch(res.locals.token, `/api/akun/${id}`, {
      method: 'DELETE',
    });
    if (!result.ok) {
      redirectWithMessage(
        res,
        '/akun',
        'galat',
        apiErrorMessage(result.data, 'Gagal menghapus akun.')
      );
      return;
    }
    redirectWithMessage(res, '/akun', 'pesan', `Akun #${id} berhasil dihapus.`);
  })
);

/* ------------------------------------------------------------------- logs */

app.get(
  '/logs',
  requireAdmin,
  wrap(async (req, res) => {
    const result = await apiFetch(res.locals.token, '/api/logs/summary');
    if (!result.ok) {
      renderErrorPage(
        res,
        502,
        apiErrorMessage(result.data, 'Gagal memuat ringkasan log.')
      );
      return;
    }
    res.render('logs', {
      title: 'Log Aktivitas',
      summary: result.data,
    });
  })
);

/* ------------------------------------------------------------- monitoring */

app.get(
  '/monitoring',
  requireAdmin,
  wrap(async (req, res) => {
    const { token } = res.locals;
    const [loanRes, alatRes] = await Promise.all([
      apiFetch(token, '/api/peminjaman'),
      apiFetch(token, '/api/alat'),
    ]);
    if (!loanRes.ok) {
      renderErrorPage(
        res,
        502,
        apiErrorMessage(loanRes.data, 'Gagal memuat data monitoring.')
      );
      return;
    }
    const alatList =
      alatRes.ok && Array.isArray(alatRes.data) ? alatRes.data : [];
    const alatMap = new Map(alatList.map((item) => [item.id, item]));
    const loans = enrichLoans(
      Array.isArray(loanRes.data) ? loanRes.data : [],
      alatMap
    );
    res.render('monitoring', {
      title: 'Monitoring',
      antrean: loans.filter((loan) => loan.status === 'menunggu'),
      wsUrl: wsUrlFor(token),
      pageScript: '/js/monitoring.js',
    });
  })
);

/* ------------------------------------------------------------- 404 & error */

app.use((req, res) => {
  if (req.path.startsWith('/api')) {
    res.status(404).json({ detail: 'Endpoint tidak ditemukan.' });
    return;
  }
  renderErrorPage(res, 404, 'Halaman yang kamu cari tidak ditemukan.');
});

app.use((err, req, res, next) => {
  console.error(err);
  if (res.headersSent) {
    next(err);
    return;
  }
  if (req.path.startsWith('/api')) {
    res.status(500).json({ detail: 'Terjadi kesalahan pada server frontend.' });
    return;
  }
  renderErrorPage(res, 500, 'Terjadi kesalahan yang tidak terduga.');
});

if (require.main === module) {
  app.listen(PORT, HOST, () => {
    console.log(
      `Frontend listening on http://${HOST}:${PORT} (backend: ${BACKEND_URL})`
    );
  });
}

module.exports = app;

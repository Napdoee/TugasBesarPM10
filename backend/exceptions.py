"""Domain exceptions for the lab management system."""


class DomainError(Exception):
    """Base class for all business rule violations."""


class InvalidToolNameError(DomainError):
    """Raised when a tool name is shorter than three characters."""

    def __init__(self, message: str = "Nama alat minimal 3 karakter.") -> None:
        super().__init__(message)


class InvalidStockError(DomainError):
    """Raised when stock would fall below zero or exceed stok_total."""

    def __init__(
        self, message: str = "Stok tidak boleh kurang dari 0 atau melebihi stok total."
    ) -> None:
        super().__init__(message)


class ToolNotFoundError(DomainError):
    """Raised when a tool id does not exist."""

    def __init__(self, message: str = "Alat tidak ditemukan.") -> None:
        super().__init__(message)


class LoanNotFoundError(DomainError):
    """Raised when a loan id does not exist."""

    def __init__(self, message: str = "Peminjaman tidak ditemukan.") -> None:
        super().__init__(message)


class InsufficientStockError(DomainError):
    """Raised when requested quantity exceeds available stock."""

    def __init__(self, message: str = "Stok alat tidak mencukupi.") -> None:
        super().__init__(message)


class InvalidStatusError(DomainError):
    """Raised when a loan status transition is not allowed."""

    def __init__(
        self, message: str = "Perubahan status peminjaman tidak diizinkan."
    ) -> None:
        super().__init__(message)


class ToolInUseError(DomainError):
    """Raised when deleting a tool that still has loans."""

    def __init__(
        self,
        message: str = "Alat tidak dapat dihapus karena masih digunakan dalam peminjaman.",
    ) -> None:
        super().__init__(message)


class AuthenticationError(DomainError):
    """Raised when a request has no valid session token."""

    def __init__(self, message: str = "Sesi tidak valid atau sudah berakhir.") -> None:
        super().__init__(message)


class InvalidCredentialsError(DomainError):
    """Raised when login credentials do not match."""

    def __init__(self, message: str = "Username atau password salah.") -> None:
        super().__init__(message)


class AuthorizationError(DomainError):
    """Raised when an authenticated account lacks permission."""

    def __init__(self, message: str = "Akses ditolak. Fitur ini hanya untuk admin.") -> None:
        super().__init__(message)


class AccountNotFoundError(DomainError):
    """Raised when an account id does not exist."""

    def __init__(self, message: str = "Akun tidak ditemukan.") -> None:
        super().__init__(message)


class DuplicateAccountError(DomainError):
    """Raised when a username or class name is already registered."""

    def __init__(
        self,
        message: str = "Username atau akun kelas tersebut sudah terdaftar.",
    ) -> None:
        super().__init__(message)


class InvalidAccountError(DomainError):
    """Raised when an admin tries to manage an invalid account."""

    def __init__(self, message: str = "Akun tidak dapat diubah.") -> None:
        super().__init__(message)


class FeedbackNotFoundError(DomainError):
    """Raised when feedback id does not exist."""

    def __init__(self, message: str = "Umpan balik tidak ditemukan.") -> None:
        super().__init__(message)


class InvalidFeedbackError(DomainError):
    """Raised when feedback payload or status is invalid."""

    def __init__(self, message: str = "Data umpan balik tidak valid.") -> None:
        super().__init__(message)

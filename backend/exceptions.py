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

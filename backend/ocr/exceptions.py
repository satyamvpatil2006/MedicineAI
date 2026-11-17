
class OCRError(Exception):
    http_status = 400
    code = "OCR_ERROR"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class InvalidImageError(OCRError):
    http_status = 400
    code = "INVALID_IMAGE"


class FileTooLargeError(OCRError):
    http_status = 413
    code = "FILE_TOO_LARGE"


class UnsupportedFileTypeError(OCRError):
    http_status = 415
    code = "UNSUPPORTED_FILE_TYPE"

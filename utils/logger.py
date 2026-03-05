import logging
from logging import Logger


def get_logger(name: str = __name__) -> Logger:
    """
    프로젝트 전역에서 공통적으로 사용할 로거를 생성합니다.

    Args:
        name (str): 로거 이름. 기본값은 현재 모듈 이름(__name__).

    Returns:
        Logger: Python 표준 logging.Logger 객체
    """
    logger = logging.getLogger(name)

    # 중복 핸들러 방지
    if not logger.handlers:
        # 콘솔 출력용 핸들러 추가
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            fmt="[%(asctime)s] [%(levelname)s] %(name)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        # 로그 레벨 설정 (INFO 또는 DEBUG)
        logger.setLevel(logging.INFO)

    return logger

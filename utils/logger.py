import logging
import sys
import os

def get_logger(name: str) -> logging.Logger:
    """
    Creates and configures a uniform logger for the AI Intelligence Layer.
    Logs events to console and a file.
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        
        # Console handler
        ch = logging.StreamHandler(sys.stdout)
        ch.setFormatter(formatter)
        logger.addHandler(ch)
        
        # File handler
        log_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'intelli_credit.log')
        fh = logging.FileHandler(log_file)
        fh.setFormatter(formatter)
        logger.addHandler(fh)
        
    return logger

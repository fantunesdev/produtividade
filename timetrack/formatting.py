def format_duration(seconds):
    hours, remainder = divmod(seconds, 3600)
    minutes, _ = divmod(remainder, 60)
    return f'{hours}h {minutes:02}m' if hours else f'{minutes}m'

class ActionNotice(ValueError):
    """A routine condition the player can resolve from the current screen."""


def helper_error(payload, message):
    if payload.get('notice') is True:
        return ActionNotice(message)
    return ValueError(message)

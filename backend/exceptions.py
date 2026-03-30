class NotVerifiedError(Exception):
    """ Custom error when a user is not verified """
    pass

class DuplicateEmailError(Exception):
    """ Custom error when a user tries to change email to an already existing one """
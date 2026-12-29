from flask import Flask

YEAR = 365 * 24 * 60 * 60


class LabelSmith(Flask):
    # Fonts and Konva never change once they're there (a new Konva gets a new
    # ?v= in the page), so browsers can keep them. Otherwise every visit
    # re-checks each of a hundred-odd font files before drawing anything.
    def get_send_file_max_age(self, filename):
        if filename and filename.startswith(('fonts/', 'vendor/')):
            return YEAR
        return super().get_send_file_max_age(filename)


def create_app(config):
    app = LabelSmith(__name__)
    app.config.update(config)

    from .routes import bp
    app.register_blueprint(bp)

    return app

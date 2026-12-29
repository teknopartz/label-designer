from PIL import Image
from flask import Blueprint, current_app, render_template, request, jsonify, send_file

from .printer import PrinterQueue, PrinterOffline
from . import assets
from . import label_store

bp = Blueprint('main', __name__)


@bp.route('/')
def index():
    return render_template('index.html')


def _load_uploaded_image():
    file = request.files.get('image')
    if file is None:
        return None, ("No image received", 400)
    try:
        img = Image.open(file.stream)
        img.load()
    except Exception:
        return None, ("Uploaded file isn't a valid image", 400)
    return img, None


def _printer():
    return PrinterQueue(
        model=current_app.config['PRINTER_MODEL'],
        device_specifier=current_app.config['PRINTER_DEVICE'],
        label_size=current_app.config['LABEL_SIZE'],
    )


# Polled by the editor so it can warn that the printer is off before you
# press Print, rather than only after.
@bp.route('/api/printer/status')
def printer_status():
    return jsonify(online=_printer().device_present())


@bp.route('/api/print', methods=['POST'])
def print_label():
    img, error = _load_uploaded_image()
    if error:
        message, status = error
        return jsonify(success=False, message=message), status

    printer = _printer()

    if not printer.device_present():
        return jsonify(
            success=False,
            message="Printer not found — is it switched on?",
        ), 503

    printer.add_label_to_queue(img, count=1, cut=True)

    try:
        printer.process_queue()
    except PrinterOffline as e:
        return jsonify(success=False, message=str(e)), 503
    except Exception as e:
        current_app.logger.exception("Print failed")
        return jsonify(success=False, message=str(e)), 500

    return jsonify(success=True)


@bp.route('/api/fonts/search')
def fonts_search():
    q = request.args.get('q', '')
    category = request.args.get('category') or None
    # A category browse needs no query text; a plain name search still
    # needs at least a couple characters to avoid dumping the whole list.
    if len(q) < 2 and not category:
        return jsonify([])
    try:
        return jsonify(assets.search_fonts(q, category=category))
    except Exception as e:
        current_app.logger.exception("Font search failed")
        return jsonify(error=str(e)), 502


@bp.route('/api/fonts/categories')
def font_categories():
    try:
        return jsonify(assets.list_font_categories())
    except Exception as e:
        current_app.logger.exception("Font category list failed")
        return jsonify(error=str(e)), 502


@bp.route('/api/fonts/installed')
def fonts_installed():
    return jsonify(assets.installed_fonts())


@bp.route('/api/fonts/install', methods=['POST'])
def fonts_install():
    font_id = (request.get_json(silent=True) or {}).get('id') or request.form.get('id')
    if not font_id:
        return jsonify(error='missing id'), 400
    try:
        return jsonify(assets.install_font(font_id))
    except Exception as e:
        current_app.logger.exception("Font install failed")
        return jsonify(error=str(e)), 502


def _offset():
    return max(0, request.args.get('offset', 0, type=int))


@bp.route('/api/icons/sets')
def icon_sets():
    return jsonify(assets.list_icon_sets())


# Icons come a page at a time: the picker asks for the next one, with an
# offset, as you scroll towards the end of what it has.
@bp.route('/api/icons/<prefix>/search')
def icons_search(prefix):
    q = request.args.get('q', '')
    if len(q) < 2:
        return jsonify([])
    try:
        return jsonify(assets.search_icons(prefix, q, offset=_offset()))
    except Exception as e:
        current_app.logger.exception("Icon search failed")
        return jsonify(error=str(e)), 502


@bp.route('/api/icons/<prefix>/categories')
def icon_categories(prefix):
    try:
        return jsonify(assets.list_icon_categories(prefix))
    except Exception as e:
        current_app.logger.exception("Icon category list failed")
        return jsonify(error=str(e)), 502


@bp.route('/api/icons/<prefix>/categories/<path:category>')
def icon_category(prefix, category):
    try:
        return jsonify(assets.icons_in_category(prefix, category, offset=_offset()))
    except Exception as e:
        current_app.logger.exception("Icon category fetch failed")
        return jsonify(error=str(e)), 502


@bp.route('/api/icons/<prefix>/<name>.svg')
def icon_svg(prefix, name):
    try:
        path = assets.get_icon_svg_path(prefix, name)
    except Exception as e:
        return jsonify(error=str(e)), 404
    return send_file(path, mimetype='image/svg+xml', max_age=30 * 24 * 60 * 60)


@bp.route('/api/templates')
def templates_list():
    return jsonify(label_store.list_templates())


@bp.route('/api/templates/<name>', methods=['GET'])
def templates_get(name):
    try:
        return jsonify(label_store.load_template(name))
    except FileNotFoundError:
        return jsonify(error='not found'), 404
    except ValueError as e:
        return jsonify(error=str(e)), 400


@bp.route('/api/templates/<name>', methods=['PUT'])
def templates_save(name):
    data = request.get_json(silent=True)
    if data is None:
        return jsonify(error='missing JSON body'), 400
    try:
        label_store.save_template(name, data)
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(success=True)


@bp.route('/api/templates/<name>', methods=['DELETE'])
def templates_delete(name):
    try:
        label_store.delete_template(name)
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(success=True)

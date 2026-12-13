import json
import os
import re

templates_path = os.path.join(os.path.dirname(__file__), "..", "templates")
front_template_path = os.path.join(templates_path, "front.html")
back_template_path = os.path.join(templates_path, "back.html")
stylescss_path = os.path.abspath(os.path.join(templates_path, "styles.css"))
sample_data_path = os.path.join(os.path.dirname(__file__), "sample.json")
out_path = os.path.join(os.path.dirname(__file__), "out")

fields = {}
front = ""
back = ""


def render_fields(template: str, fields: dict) -> str:

    def keep_if_existed(template):
        exp = r"\{\{#(\w+)\}\}(.*?)(\{\{/\1\}\})"

        def replace(m: re.Match[str]) -> str:
            if fields.get(m.group(1), "").strip() != "":
                return re.sub(exp, replace, m.group(2), flags=re.DOTALL)
            return ""

        return re.sub(exp, replace, template, flags=re.DOTALL)

    def keep_if_not_existed(template):
        exp = r"\{\{\^(\w+)\}\}(.*?)\{\{/\1\}\}"

        def replace(m: re.Match[str]) -> str:
            if fields.get(m.group(1), "").strip() == "":
                return m.group(2)
            return ""

        return re.sub(exp, replace, template, flags=re.DOTALL)

    def replace_field(template, field_name, field_value):
        exp = "{{%s}}" % field_name
        return template.replace(exp, field_value)

    template = keep_if_existed(template)

    template = keep_if_not_existed(template)

    for fn, fv in fields.items():
        template = replace_field(template, fn, fv)
        # print(template)

    return template


def render_back(rendered_front: str, back_template: str) -> str:
    exp = "{{FrontSide}}"
    return back_template.replace(exp, rendered_front)


def write_out(front: str, back: str):
    style_tag = """<link rel="stylesheet" href="%s" />\n""" % stylescss_path
    start_card_tag = """<body class="card">\n"""
    end_card_tag = """\n</body>"""
    out_front = style_tag + start_card_tag + front + end_card_tag
    out_back = style_tag + start_card_tag + back + end_card_tag

    if not os.path.exists(out_path):
        os.mkdir(out_path)

    with open(os.path.join(out_path, "rendered_front.html"), "w") as rf:
        rf.write(out_front)

    with open(os.path.join(out_path, "rendered_back.html"), "w") as rb:
        rb.write(out_back)


if __name__ == "__main__":

    with open(sample_data_path, "r") as sample:
        fields = json.load(sample)

    with open(front_template_path, "r") as fp:
        front = fp.read()

    with open(back_template_path, "r") as bp:
        back = bp.read()
    rendered_front = render_fields(front, fields)
    rendered_back = render_back(rendered_front, render_fields(back, fields))
    write_out(front=rendered_front, back=rendered_back)

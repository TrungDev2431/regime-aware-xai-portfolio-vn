"""Exercise every historical viewer and each public panel with Streamlit."""

from streamlit.testing.v1 import AppTest


def display(app):
    app.run(timeout=60)
    assert not app.exception and not app.error, (app.exception, app.error)
    assert app.dataframe or app.metric or len(app.get("subheader")) == 2, [
        w.value for w in app.warning
    ]


def main():
    app = AppTest.from_file("../dashboard/app.py")
    display(app)
    for source in ["clean-smoke", "final-core", "replay-full"]:
        app.sidebar.selectbox[0].select(source)
        for page in app.sidebar.radio[0].options[:-1]:
            app.sidebar.radio[0].set_value(page)
            display(app)
            print(source, page, "PASS")
    app.sidebar.radio[0].set_value("Extended comparisons")
    display(app)
    for name in app.selectbox[0].options:
        app.selectbox[0].select(name)
        display(app)
        print(name, "PASS")
    app = AppTest.from_file("../dashboard/pages/1_Recovery.py")
    display(app)
    for name in app.radio[0].options:
        app.radio[0].set_value(name)
        display(app)
        print(name, "PASS")
    app = AppTest.from_file("../dashboard/pages/2_Feature_audit.py")
    display(app)
    for panel in app.radio[0].options:
        for family in app.radio[1].options:
            app.radio[0].set_value(panel)
            app.radio[1].set_value(family)
            display(app)
            print(panel, family, "PASS")


if __name__ == "__main__":
    main()

"""Бомжемон. Запуск: python main.py   (без титров: python main.py --no-intro или BOMZHEMON_SKIP_INTRO=1)"""
import os
import sys
import traceback

from game.core import paths
from game.core.app import App
from game.scenes.intro import IntroScene
from game.scenes.title import TitleScene


def main():
    try:
        app = App()
        app.push(TitleScene(app))
        if "--no-intro" not in sys.argv and not os.environ.get("BOMZHEMON_SKIP_INTRO"):
            app.push(IntroScene(app, "launch"))      # титры поверх меню; по окончании или Esc открывается главное меню
        app.run()
    except SystemExit:
        raise
    except BaseException:   # в оконной сборке консоли нет - пишем причину в crash.log рядом с игрой
        try:
            paths.CRASH_LOG.write_text(traceback.format_exc(), encoding="utf-8")
        except OSError:
            pass
        raise


if __name__ == "__main__":
    main()

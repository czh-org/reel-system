"""适配器在出片前停下时抛出的错误。"""


class RenderError(Exception):
    """输入不合法，或运行环境缺少出片所需的字体与编码工具。"""

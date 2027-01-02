"""Verifica combinações de cores sólidas efetivamente exibidas no navegador."""

import re


def luminance(rgb):
    def linear(channel):
        value = int(channel) / 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = map(linear, re.findall(r"\d+", rgb))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(locator, foreground="color"):
    """Razão WCAG entre uma propriedade de cor e o primeiro fundo opaco."""
    colors = locator.evaluate(
        """(element, property) => {
            const color = getComputedStyle(element)[property];
            let node = element;
            while (node) {
                const style = getComputedStyle(node);
                if (style.backgroundImage !== 'none') throw Error('Fundo com imagem');
                if (style.backgroundColor !== 'rgba(0, 0, 0, 0)') {
                    return [color, style.backgroundColor];
                }
                node = node.parentElement;
            }
            throw Error('Fundo não encontrado');
        }""",
        foreground,
    )
    low, high = sorted(map(luminance, colors))
    return (high + 0.05) / (low + 0.05)

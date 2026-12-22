"""Install the validated SP draw attribution call in regenerated C++."""

from pathlib import Path
import sys

FUNCTION = "PPC_FUNC_IMPL(__imp__sub_8214C2B8) {"
SITE = "\tctx.lr = 0x8214C320;\n\tPPC_CALL_INDIRECT_FUNC(ctx.ctr.u32);"
DECLARATION = 'extern "C" void FirstCorpseNativeDraw(uint8_t*, uint32_t, uint32_t, uint32_t, uint32_t, bool);'
CALL = "\tFirstCorpseNativeDraw(base, ctx.r27.u32, ctx.r31.u32, ctx.ctr.u32, uint32_t(ctx.lr), false);"


def patch(directory):
    matches = []
    for path in directory.glob("ppc_recomp.*.cpp"):
        text = path.read_text()
        if FUNCTION in text:
            matches.append((path, text))
    if len(matches) != 1:
        raise ValueError("Could not identify the SP native draw function")
    path, text = matches[0]
    start = text.index(FUNCTION)
    end = text.index("\n}", start)
    function = text[start:end]
    if function.count(CALL) == 1 and text.count(DECLARATION) == 1:
        return
    if function.count(SITE) != 1 or text.count(FUNCTION) != 1 or DECLARATION in text:
        raise ValueError("Unexpected instructions at the native SP draw call")
    function = function.replace(SITE, SITE.replace("\n", "\n" + CALL + "\n"))
    path.write_text(text[:start] + DECLARATION + "\n" + function + text[end:])


if __name__ == "__main__":
    patch(Path(sys.argv[1]))

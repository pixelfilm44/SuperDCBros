"""Self-contained two-pass WDC 65816 assembler & SNES LoROM builder.

Generates spec-compliant 256 KB (8-bank) LoROM `.sfc` images with:
- Exact bank mapping: bank b mapped to CPU $b:8000-$FFFF (ROM offset b*0x8000)
- Automatic M (accumulator) and X (index) flag tracking on SEP/REP
- Strict 8-bit branch range checking (-128..+127)
- SNES LoROM internal header at $7FC0-$7FFF with exact checksum & complement
"""

from __future__ import annotations

import re
import struct
from typing import Dict, List, Optional, Tuple

BANK_SIZE = 0x8000
DEFAULT_BANKS = 8  # 256 KB

# Opcode table: mnemonic -> {mode: opcode}
# Modes: imp, acc, imm, dp, dpx, dpy, abs, absx, absy, long, longx,
#        ind, indx, indy, indly, rel, rel16, imm8_raw
OPCODES: Dict[str, Dict[str, int]] = {
    "ADC": {"imm": 0x69, "dp": 0x65, "dpx": 0x75, "abs": 0x6D, "absx": 0x7D, "absy": 0x79, "long": 0x6F, "longx": 0x7F, "indy": 0x71},
    "AND": {"imm": 0x29, "dp": 0x25, "dpx": 0x35, "abs": 0x2D, "absx": 0x3D, "absy": 0x39, "long": 0x2F, "longx": 0x3F, "indy": 0x31},
    "ASL": {"acc": 0x0A, "dp": 0x06, "dpx": 0x16, "abs": 0x0E, "absx": 0x1E},
    "BCC": {"rel": 0x90},
    "BCS": {"rel": 0xB0},
    "BEQ": {"rel": 0xF0},
    "BIT": {"imm": 0x89, "dp": 0x24, "dpx": 0x34, "abs": 0x2C, "absx": 0x3C},
    "BMI": {"rel": 0x30},
    "BNE": {"rel": 0xD0},
    "BPL": {"rel": 0x10},
    "BRA": {"rel": 0x80},
    "BRL": {"rel16": 0x82},
    "BVC": {"rel": 0x50},
    "BVS": {"rel": 0x70},
    "CLC": {"imp": 0x18},
    "CLD": {"imp": 0xD8},
    "CLI": {"imp": 0x58},
    "CLV": {"imp": 0xB8},
    "CMP": {"imm": 0xC9, "dp": 0xC5, "dpx": 0xD5, "abs": 0xCD, "absx": 0xDD, "absy": 0xD9, "long": 0xCF, "longx": 0xDF, "indy": 0xD1},
    "CPX": {"imm": 0xE0, "dp": 0xE4, "abs": 0xEC},
    "CPY": {"imm": 0xC0, "dp": 0xC4, "abs": 0xCC},
    "DEC": {"acc": 0x3A, "dp": 0xC6, "dpx": 0xD6, "abs": 0xCE, "absx": 0xDE},
    "DEX": {"imp": 0xCA},
    "DEY": {"imp": 0x88},
    "EOR": {"imm": 0x49, "dp": 0x45, "dpx": 0x55, "abs": 0x4D, "absx": 0x5D, "absy": 0x59, "long": 0x4F, "longx": 0x5F, "indy": 0x51},
    "INC": {"acc": 0x1A, "dp": 0xE6, "dpx": 0xF6, "abs": 0xEE, "absx": 0xFE},
    "INX": {"imp": 0xE8},
    "INY": {"imp": 0xC8},
    "JMP": {"abs": 0x4C, "ind": 0x6C, "indx": 0x7C, "long": 0x5C},
    "JML": {"long": 0x5C},
    "JSL": {"long": 0x22},
    "JSR": {"abs": 0x20, "indx": 0xFC},
    "LDA": {"imm": 0xA9, "dp": 0xA5, "dpx": 0xB5, "abs": 0xAD, "absx": 0xBD, "absy": 0xB9, "long": 0xAF, "longx": 0xBF, "indy": 0xB1, "indl": 0xA7, "indly": 0xB7},
    "LDX": {"imm": 0xA2, "dp": 0xA6, "dpy": 0xB6, "abs": 0xAE, "absy": 0xBE},
    "LDY": {"imm": 0xA0, "dp": 0xA4, "dpx": 0xB4, "abs": 0xAC, "absx": 0xBC},
    "LSR": {"acc": 0x4A, "dp": 0x46, "dpx": 0x56, "abs": 0x4E, "absx": 0x5E},
    "NOP": {"imp": 0xEA},
    "ORA": {"imm": 0x09, "dp": 0x05, "dpx": 0x15, "abs": 0x0D, "absx": 0x1D, "absy": 0x19, "long": 0x0F, "longx": 0x1F, "indy": 0x11},
    "PHA": {"imp": 0x48},
    "PHB": {"imp": 0x8B},
    "PHD": {"imp": 0x0B},
    "PHK": {"imp": 0x4B},
    "PHP": {"imp": 0x08},
    "PHX": {"imp": 0xDA},
    "PHY": {"imp": 0x5A},
    "PLA": {"imp": 0x68},
    "PLB": {"imp": 0xAB},
    "PLD": {"imp": 0x2B},
    "PLP": {"imp": 0x28},
    "PLX": {"imp": 0xFA},
    "PLY": {"imp": 0x7A},
    "REP": {"imm8_raw": 0xC2},
    "ROL": {"acc": 0x2A, "dp": 0x26, "dpx": 0x36, "abs": 0x2E, "absx": 0x3E},
    "ROR": {"acc": 0x6A, "dp": 0x66, "dpx": 0x76, "abs": 0x6E, "absx": 0x7E},
    "RTI": {"imp": 0x40},
    "RTL": {"imp": 0x6B},
    "RTS": {"imp": 0x60},
    "SBC": {"imm": 0xE9, "dp": 0xE5, "dpx": 0xF5, "abs": 0xED, "absx": 0xFD, "absy": 0xF9, "long": 0xEF, "longx": 0xFF, "indy": 0xF1},
    "SEC": {"imp": 0x38},
    "SED": {"imp": 0xF8},
    "SEI": {"imp": 0x78},
    "SEP": {"imm8_raw": 0xE2},
    "STA": {"dp": 0x85, "dpx": 0x95, "abs": 0x8D, "absx": 0x9D, "absy": 0x99, "long": 0x8F, "longx": 0x9F, "indy": 0x91, "indly": 0x97},
    "STP": {"imp": 0xDB},
    "STX": {"dp": 0x86, "dpy": 0x96, "abs": 0x8E},
    "STY": {"dp": 0x84, "dpx": 0x94, "abs": 0x8C},
    "STZ": {"dp": 0x64, "dpx": 0x74, "abs": 0x9C, "absx": 0x9E},
    "TAX": {"imp": 0xAA},
    "TAY": {"imp": 0xA8},
    "TCD": {"imp": 0x5B},
    "TCS": {"imp": 0x1B},
    "TDC": {"imp": 0x7B},
    "TRB": {"dp": 0x14, "abs": 0x1C},
    "TSB": {"dp": 0x04, "abs": 0x0C},
    "TSC": {"imp": 0x3B},
    "TSX": {"imp": 0xBA},
    "TXA": {"imp": 0x8A},
    "TXS": {"imp": 0x9A},
    "TXY": {"imp": 0x9B},
    "TYA": {"imp": 0x98},
    "TYX": {"imp": 0xBB},
    "WAI": {"imp": 0xCB},
    "XBA": {"imp": 0xEB},
    "XCE": {"imp": 0xFB},
}

ACC_16_MNEMONICS = {"LDA", "ADC", "AND", "BIT", "CMP", "EOR", "ORA", "SBC"}
IDX_16_MNEMONICS = {"LDX", "LDY", "CPX", "CPY"}
BRANCH_MNEMONICS = {"BCC", "BCS", "BEQ", "BMI", "BNE", "BPL", "BRA", "BVC", "BVS"}


class AsmError(Exception):
    pass


class Assembler65816:
    def __init__(self, num_banks: int = DEFAULT_BANKS):
        self.num_banks = num_banks
        self.rom = bytearray(num_banks * BANK_SIZE)
        self.symbols: Dict[str, int] = {}
        self.blobs: Dict[str, bytes] = {}
        self.bank = 0
        self.pc = 0x8000
        self.m8 = True
        self.x8 = True
        self.scope = ""

    def add_blob(self, name: str, data: bytes) -> None:
        self.blobs[name] = bytes(data)

    def define(self, name: str, value: int) -> None:
        self.symbols[name] = value

    def _strip_comment(self, line: str) -> str:
        if ";" in line:
            line = line.split(";", 1)[0]
        return line.strip()

    def _qualify(self, name: str) -> str:
        if name.startswith(".") and self.scope:
            return f"{self.scope}{name}"
        return name

    def _eval_expr(self, expr: str, pass_num: int, line_no: int) -> int:
        expr = expr.strip()
        if not expr:
            raise AsmError(f"Line {line_no}: empty expression")

        # Unary byte selectors: <expr, >expr, ^expr
        if expr[0] in "<>^":
            op = expr[0]
            val = self._eval_expr(expr[1:], pass_num, line_no)
            if op == "<":
                return val & 0xFF
            if op == ">":
                return (val >> 8) & 0xFF
            return (val >> 16) & 0xFF

        # Replace hex $xx, binary %bb, char 'x', and identifiers
        def repl(m: re.Match) -> str:
            tok = m.group(0)
            if tok.startswith("$"):
                return str(int(tok[1:], 16))
            if tok.startswith("%"):
                return str(int(tok[1:], 2))
            if tok.startswith("'") and tok.endswith("'") and len(tok) == 3:
                return str(ord(tok[1]))
            if tok.isdigit():
                return tok
            qname = self._qualify(tok)
            if qname in self.symbols:
                return str(self.symbols[qname])
            if tok in self.symbols:
                return str(self.symbols[tok])
            if pass_num == 1:
                return "0"
            raise AsmError(f"Line {line_no}: undefined symbol '{tok}' (in '{expr}')")

        pattern = r"\$[0-9A-Fa-f]+|%[01]+|'.'|(?<![A-Za-z0-9_])[0-9]+|(?<![A-Za-z0-9_])\.?[A-Za-z_][A-Za-z0-9_.]*"
        py_expr = re.sub(pattern, repl, expr)
        # Allow integer division // or /
        if not re.fullmatch(r"[0-9+\-*/()&|^~<> \t]+", py_expr):
            raise AsmError(f"Line {line_no}: invalid expression '{expr}' -> '{py_expr}'")
        try:
            val = int(eval(py_expr, {"__builtins__": {}}, {}))
        except Exception as exc:
            raise AsmError(f"Line {line_no}: failed to eval '{expr}': {exc}") from exc
        return val

    def _emit_byte(self, b: int, pass_num: int, line_no: int) -> None:
        if self.pc < 0x8000 or self.pc > 0xFFFF:
            raise AsmError(f"Line {line_no}: PC ${self.pc:04X} outside LoROM bank range $8000-$FFFF")
        if pass_num == 2:
            off = self.bank * BANK_SIZE + (self.pc - 0x8000)
            if off >= len(self.rom):
                raise AsmError(f"Line {line_no}: ROM overflow at bank {self.bank} pc ${self.pc:04X}")
            self.rom[off] = b & 0xFF
        self.pc += 1

    def _emit_word(self, w: int, pass_num: int, line_no: int) -> None:
        self._emit_byte(w & 0xFF, pass_num, line_no)
        self._emit_byte((w >> 8) & 0xFF, pass_num, line_no)

    def _emit_long(self, v: int, pass_num: int, line_no: int) -> None:
        self._emit_byte(v & 0xFF, pass_num, line_no)
        self._emit_byte((v >> 8) & 0xFF, pass_num, line_no)
        self._emit_byte((v >> 16) & 0xFF, pass_num, line_no)

    def _split_csv(self, s: str) -> List[str]:
        parts = []
        buf = []
        depth = 0
        for ch in s:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            elif ch == "," and depth == 0:
                parts.append("".join(buf).strip())
                buf = []
                continue
            buf.append(ch)
        if buf:
            parts.append("".join(buf).strip())
        return [p for p in parts if p]

    def _imm_size(self, mnem: str) -> int:
        if mnem in ACC_16_MNEMONICS:
            return 1 if self.m8 else 2
        if mnem in IDX_16_MNEMONICS:
            return 1 if self.x8 else 2
        return 1

    def _is_dp_expr(self, expr: str, pass_num: int, line_no: int) -> bool:
        e = expr.strip()
        if e.startswith("z:"):
            return True
        if e.startswith("a:") or e.startswith("l:"):
            return False
        # In pass 1, forward/unresolved symbols default to absolute unless clearly <= $FF literal
        if pass_num == 1:
            # Check if all identifiers are already known constants
            tokens = re.findall(r"(?<![A-Za-z0-9_$%])\.?[A-Za-z_][A-Za-z0-9_.]*", e)
            for t in tokens:
                qt = self._qualify(t)
                if qt not in self.symbols and t not in self.symbols:
                    return False
        val = self._eval_expr(e, pass_num, line_no)
        return 0 <= val <= 0xFF

    def _parse_operand_and_emit(self, mnem: str, op: str, pass_num: int, line_no: int) -> None:
        modes = OPCODES.get(mnem)
        if modes is None:
            raise AsmError(f"Line {line_no}: unknown mnemonic '{mnem}'")

        op = op.strip()

        # Implied / Accumulator
        if not op:
            if "imp" in modes:
                self._emit_byte(modes["imp"], pass_num, line_no)
                return
            if "acc" in modes:
                self._emit_byte(modes["acc"], pass_num, line_no)
                return
            raise AsmError(f"Line {line_no}: {mnem} requires an operand")

        if op.upper() == "A" and "acc" in modes:
            self._emit_byte(modes["acc"], pass_num, line_no)
            return

        # Branch relative
        if mnem in BRANCH_MNEMONICS:
            target = self._eval_expr(op, pass_num, line_no) & 0xFFFF
            self._emit_byte(modes["rel"], pass_num, line_no)
            rel = target - (self.pc + 1)
            if pass_num == 2 and not (-128 <= rel <= 127):
                raise AsmError(f"Line {line_no}: branch {mnem} {op} out of range ({rel})")
            self._emit_byte(rel & 0xFF, pass_num, line_no)
            return

        if mnem == "BRL":
            target = self._eval_expr(op, pass_num, line_no) & 0xFFFF
            self._emit_byte(modes["rel16"], pass_num, line_no)
            rel = target - (self.pc + 2)
            if pass_num == 2 and not (-32768 <= rel <= 32767):
                raise AsmError(f"Line {line_no}: BRL {op} out of range ({rel})")
            self._emit_word(rel & 0xFFFF, pass_num, line_no)
            return

        # Immediate
        if op.startswith("#"):
            expr = op[1:].strip()
            val = self._eval_expr(expr, pass_num, line_no)
            if mnem in ("SEP", "REP"):
                self._emit_byte(modes["imm8_raw"], pass_num, line_no)
                self._emit_byte(val & 0xFF, pass_num, line_no)
                if mnem == "SEP":
                    if val & 0x20:
                        self.m8 = True
                    if val & 0x10:
                        self.x8 = True
                else:
                    if val & 0x20:
                        self.m8 = False
                    if val & 0x10:
                        self.x8 = False
                return
            if "imm" not in modes:
                raise AsmError(f"Line {line_no}: {mnem} does not support immediate mode")
            self._emit_byte(modes["imm"], pass_num, line_no)
            sz = self._imm_size(mnem)
            if sz == 1:
                self._emit_byte(val & 0xFF, pass_num, line_no)
            else:
                self._emit_word(val & 0xFFFF, pass_num, line_no)
            return

        # Indirect long indexed: [dp],Y
        m = re.fullmatch(r"\[(.+)\]\s*,\s*[Yy]", op)
        if m:
            if "indly" not in modes:
                raise AsmError(f"Line {line_no}: {mnem} does not support [dp],Y")
            val = self._eval_expr(m.group(1), pass_num, line_no)
            self._emit_byte(modes["indly"], pass_num, line_no)
            self._emit_byte(val & 0xFF, pass_num, line_no)
            return

        # Indirect long: [dp]
        m = re.fullmatch(r"\[(.+)\]", op)
        if m:
            if "indl" not in modes:
                raise AsmError(f"Line {line_no}: {mnem} does not support [dp]")
            val = self._eval_expr(m.group(1), pass_num, line_no)
            self._emit_byte(modes["indl"], pass_num, line_no)
            self._emit_byte(val & 0xFF, pass_num, line_no)
            return

        # Indirect indexed: (dp),Y
        m = re.fullmatch(r"\((.+)\)\s*,\s*[Yy]", op)
        if m:
            if "indy" not in modes:
                raise AsmError(f"Line {line_no}: {mnem} does not support (dp),Y")
            val = self._eval_expr(m.group(1), pass_num, line_no)
            self._emit_byte(modes["indy"], pass_num, line_no)
            self._emit_byte(val & 0xFF, pass_num, line_no)
            return

        # Indexed indirect: (abs,X)
        m = re.fullmatch(r"\((.+)\s*,\s*[Xx]\)", op)
        if m:
            if "indx" not in modes:
                raise AsmError(f"Line {line_no}: {mnem} does not support (abs,X)")
            val = self._eval_expr(m.group(1), pass_num, line_no)
            self._emit_byte(modes["indx"], pass_num, line_no)
            self._emit_word(val & 0xFFFF, pass_num, line_no)
            return

        # Indirect: (abs)
        m = re.fullmatch(r"\((.+)\)", op)
        if m:
            if "ind" not in modes:
                raise AsmError(f"Line {line_no}: {mnem} does not support (abs)")
            val = self._eval_expr(m.group(1), pass_num, line_no)
            self._emit_byte(modes["ind"], pass_num, line_no)
            self._emit_word(val & 0xFFFF, pass_num, line_no)
            return

        # Indexed ,X or ,Y
        m = re.fullmatch(r"(.+)\s*,\s*([XxYy])", op)
        if m:
            raw_expr, idx_reg = m.group(1).strip(), m.group(2).upper()
            forced_long = raw_expr.startswith("l:")
            forced_abs = raw_expr.startswith("a:")
            forced_dp = raw_expr.startswith("z:")
            clean_expr = raw_expr[2:].strip() if raw_expr[:2] in ("l:", "a:", "z:") else raw_expr

            val = self._eval_expr(clean_expr, pass_num, line_no)
            if idx_reg == "X":
                if forced_long or (not forced_abs and not forced_dp and val > 0xFFFF):
                    if "longx" not in modes:
                        raise AsmError(f"Line {line_no}: {mnem} does not support long,X")
                    self._emit_byte(modes["longx"], pass_num, line_no)
                    self._emit_long(val & 0xFFFFFF, pass_num, line_no)
                    return
                is_dp = forced_dp or (
                    not forced_abs and "dpx" in modes and self._is_dp_expr(raw_expr, pass_num, line_no)
                )
                if is_dp:
                    self._emit_byte(modes["dpx"], pass_num, line_no)
                    self._emit_byte(val & 0xFF, pass_num, line_no)
                else:
                    if "absx" not in modes:
                        raise AsmError(f"Line {line_no}: {mnem} does not support abs,X")
                    self._emit_byte(modes["absx"], pass_num, line_no)
                    self._emit_word(val & 0xFFFF, pass_num, line_no)
                return
            else:
                is_dp = forced_dp or (
                    not forced_abs and "dpy" in modes and self._is_dp_expr(raw_expr, pass_num, line_no)
                )
                if is_dp:
                    self._emit_byte(modes["dpy"], pass_num, line_no)
                    self._emit_byte(val & 0xFF, pass_num, line_no)
                else:
                    if "absy" not in modes:
                        raise AsmError(f"Line {line_no}: {mnem} does not support abs,Y")
                    self._emit_byte(modes["absy"], pass_num, line_no)
                    self._emit_word(val & 0xFFFF, pass_num, line_no)
                return

        # Direct, Absolute, or Long
        raw_expr = op
        forced_long = raw_expr.startswith("l:")
        forced_abs = raw_expr.startswith("a:")
        forced_dp = raw_expr.startswith("z:")
        clean_expr = raw_expr[2:].strip() if raw_expr[:2] in ("l:", "a:", "z:") else raw_expr
        val = self._eval_expr(clean_expr, pass_num, line_no)

        if mnem in ("JSL", "JML"):
            self._emit_byte(modes["long"], pass_num, line_no)
            self._emit_long(val & 0xFFFFFF, pass_num, line_no)
            return

        if forced_long or (not forced_abs and not forced_dp and "long" in modes and val > 0xFFFF):
            if "long" not in modes:
                raise AsmError(f"Line {line_no}: {mnem} does not support long")
            self._emit_byte(modes["long"], pass_num, line_no)
            self._emit_long(val & 0xFFFFFF, pass_num, line_no)
            return

        is_dp = forced_dp or (
            not forced_abs and "dp" in modes and self._is_dp_expr(raw_expr, pass_num, line_no)
        )
        if is_dp:
            self._emit_byte(modes["dp"], pass_num, line_no)
            self._emit_byte(val & 0xFF, pass_num, line_no)
        else:
            if "abs" not in modes:
                raise AsmError(f"Line {line_no}: {mnem} does not support abs")
            self._emit_byte(modes["abs"], pass_num, line_no)
            self._emit_word(val & 0xFFFF, pass_num, line_no)

    def _run_pass(self, lines: List[str], pass_num: int) -> None:
        self.bank = 0
        self.pc = 0x8000
        self.m8 = True
        self.x8 = True
        self.scope = ""

        for idx, raw_line in enumerate(lines, start=1):
            line = self._strip_comment(raw_line)
            if not line:
                continue

            # Label definition (possibly followed by instruction on same line)
            while True:
                m_lbl = re.match(r"^(\.?[A-Za-z_][A-Za-z0-9_]*):\s*(.*)$", line)
                if not m_lbl:
                    break
                lbl, rest = m_lbl.group(1), m_lbl.group(2)
                if lbl.startswith("."):
                    qname = f"{self.scope}{lbl}" if self.scope else lbl
                else:
                    self.scope = lbl
                    qname = lbl
                full_addr = (self.bank << 16) | self.pc
                if pass_num == 1:
                    if qname in self.symbols:
                        # Allow redefining only if identical (e.g. re-pass)
                        pass
                    self.symbols[qname] = full_addr if self.bank > 0 else self.pc
                else:
                    expected = full_addr if self.bank > 0 else self.pc
                    if self.symbols.get(qname) != expected:
                        raise AsmError(
                            f"Line {idx}: phase mismatch on label '{qname}': "
                            f"pass1=${self.symbols.get(qname):X} pass2=${expected:X}"
                        )
                line = rest.strip()
                if not line:
                    break

            if not line:
                continue

            # Constant assignment: NAME = EXPR
            m_eq = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$", line)
            if m_eq:
                name, expr = m_eq.group(1), m_eq.group(2)
                val = self._eval_expr(expr, pass_num, idx)
                self.symbols[name] = val
                continue

            # Directives
            if line.startswith("."):
                parts = line.split(None, 1)
                d = parts[0].lower()
                arg = parts[1].strip() if len(parts) > 1 else ""
                if d == ".bank":
                    self.bank = self._eval_expr(arg, pass_num, idx)
                    self.pc = 0x8000
                elif d == ".org":
                    self.pc = self._eval_expr(arg, pass_num, idx) & 0xFFFF
                elif d == ".a8":
                    self.m8 = True
                elif d == ".a16":
                    self.m8 = False
                elif d == ".i8":
                    self.x8 = True
                elif d == ".i16":
                    self.x8 = False
                elif d == ".byte":
                    for item in self._split_csv(arg):
                        if (item.startswith('"') and item.endswith('"')) or (item.startswith("'") and item.endswith("'") and len(item) > 3):
                            for ch in item[1:-1]:
                                self._emit_byte(ord(ch), pass_num, idx)
                        else:
                            self._emit_byte(self._eval_expr(item, pass_num, idx), pass_num, idx)
                elif d == ".word":
                    for item in self._split_csv(arg):
                        self._emit_word(self._eval_expr(item, pass_num, idx), pass_num, idx)
                elif d == ".long":
                    for item in self._split_csv(arg):
                        self._emit_long(self._eval_expr(item, pass_num, idx), pass_num, idx)
                elif d == ".fill":
                    fparts = self._split_csv(arg)
                    count = self._eval_expr(fparts[0], pass_num, idx)
                    fill_val = self._eval_expr(fparts[1], pass_num, idx) if len(fparts) > 1 else 0
                    for _ in range(count):
                        self._emit_byte(fill_val, pass_num, idx)
                elif d == ".incblob":
                    name = arg.strip().strip('"').strip("'")
                    if name not in self.blobs:
                        raise AsmError(f"Line {idx}: unknown blob '{name}'")
                    for b in self.blobs[name]:
                        self._emit_byte(b, pass_num, idx)
                else:
                    raise AsmError(f"Line {idx}: unknown directive '{d}'")
                continue

            # Instruction
            parts = line.split(None, 1)
            mnem = parts[0].upper()
            op = parts[1].strip() if len(parts) > 1 else ""
            self._parse_operand_and_emit(mnem, op, pass_num, idx)

    def assemble(self, source: str) -> bytes:
        lines = source.splitlines()
        self._run_pass(lines, 1)
        self._run_pass(lines, 2)
        return bytes(self.rom)

    def finalize_lorom(
        self,
        title: str = "SUPER DC BROS",
        reset_label: str = "ResetHandler",
        nmi_label: str = "NmiHandler",
        empty_label: str = "EmptyHandler",
        rom_size_code: int = 0x08,  # 256 KB
        country_code: int = 0x01,   # NTSC North America
    ) -> bytes:
        """Write SNES LoROM internal header, vectors, checksum & complement."""
        title_bytes = title.upper().encode("ascii")[:21].ljust(21, b" ")
        hdr = 0x7FC0
        self.rom[hdr : hdr + 21] = title_bytes
        self.rom[0x7FD5] = 0x20  # LoROM SlowROM
        self.rom[0x7FD6] = 0x00  # ROM only
        self.rom[0x7FD7] = rom_size_code
        self.rom[0x7FD8] = 0x00  # 0 KB SRAM
        self.rom[0x7FD9] = country_code
        self.rom[0x7FDA] = 0x00  # Developer ID
        self.rom[0x7FDB] = 0x00  # Version 1.0

        # Prefill complement/checksum per SNES spec before summing
        self.rom[0x7FDC] = 0xFF
        self.rom[0x7FDD] = 0xFF
        self.rom[0x7FDE] = 0x00
        self.rom[0x7FDF] = 0x00

        reset_vec = self.symbols[reset_label] & 0xFFFF
        nmi_vec = self.symbols[nmi_label] & 0xFFFF
        empty_vec = self.symbols[empty_label] & 0xFFFF

        # Native mode vectors ($7FE4-$7FEF)
        native_vecs = [
            empty_vec,  # COP
            empty_vec,  # BRK
            empty_vec,  # ABORT
            nmi_vec,    # NMI
            0x0000,     # unused
            empty_vec,  # IRQ
        ]
        struct.pack_into("<6H", self.rom, 0x7FE4, *native_vecs)

        # Emulation mode vectors ($7FF4-$7FFF)
        emu_vecs = [
            empty_vec,  # COP
            0x0000,     # unused
            empty_vec,  # ABORT
            nmi_vec,    # NMI
            reset_vec,  # RESET
            empty_vec,  # IRQ/BRK
        ]
        struct.pack_into("<6H", self.rom, 0x7FF4, *emu_vecs)

        checksum = sum(self.rom) & 0xFFFF
        complement = checksum ^ 0xFFFF
        struct.pack_into("<HH", self.rom, 0x7FDC, complement, checksum)
        return bytes(self.rom)

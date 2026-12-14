import sys
from enum import IntEnum

class BitFieldsValue:
    def __init__(self, val):
        self._val = val
        l = []
        self._fieldnames = l
        self._fieldmask = 0
        for cls in self.__class__.mro():
            l += [k for k in cls.__dict__.keys() \
                  if not k.startswith("_")]
        for field in l:
            top, bot = getattr(self.__class__, field)
            self._fieldmask |= (-1 << (top + 1)) ^ (-1 << bot)

    def __getattribute__(self, attrname):
        if attrname.startswith("_"):
            return object.__getattribute__(self, attrname)
        top, bot = getattr(self.__class__, attrname)
        mask = (1 << (top - bot + 1)) - 1
        return (self._val >> bot) & mask

    def __str__(self):
        undecoded = self._val & ~self._fieldmask
        return ", ".join([f"{n}={getattr(self, n):x}" for n \
                          in self._fieldnames]) + f" (undecoded {undecoded:x})"

class GeneralInstr(BitFieldsValue):
    OUTADDR = 31, 19

    OPCODE2 = 18, 17
    OUTBANK = 15, 14
    OP3BANK = 13, 12
    OP2BANK = 11, 10
    OP1BANK = 9,   8
    OPCODE1 = 7,   0

class Opcode(IntEnum):
    # 0x000..0x07f are the fixed-point multiply family:
    #   opcode = (mode << 5) | (31 - shift)
    #   mode 0: FRACMULT (saturating product)
    #   mode 1: FRACMULTACC (op1 + product)
    #   mode 2: FRACMULTSUB_REV (product - op1)
    #   mode 3: FRACMULTSUB (op1 - product)
    # 0x100..0x19f alias the corresponding low-byte 0x000..0x09f opcodes.
    FRACMULT = 0x00

    ADD  = 0x80
    ADD_DIV2 = 0x81
    SUB  = 0x82
    SUB_DIV2 = 0x83
    ADD_UNS  = 0x84
    ABS  = 0x85
    MAX  = 0x86
    MIN  = 0x87
    MUX  = 0x88
    AND  = 0x89
    OR   = 0x8a
    XOR  = 0x8b
    CLR  = 0x8c
    ZERO = 0x8d
    ADD2 = 0x8e
    ADD3 = 0x8f
    ZERO2 = 0x90
    ZERO3 = 0x91
    ZERO4 = 0x92
    CLAMP = 0x93
    ROT  = 0x94
    PDM1 = 0x95 # one-in-4 decimation
    PDM2 = 0x96
    PDM3 = 0x97 # one-in-3 decimation
    PDM4 = 0x98
    PDM5 = 0x99 # one-in-5 decimation
    PDM6 = 0x9a
    CMP  = 0x9b
    CMP2 = 0x9c
    EQ   = 0x9d
    ADD4 = 0x9e
    SUB2 = 0x9f


    # ----
    # Opcodes 0xa0...0xbf have side effects and as such are not
    # modeled in Python, instead a textual description is given:

    '''
    Read value from I/O port (w/ signaling)

    The port is selected by index in top 8 bits of operand #3. Once the read
    is done, the port is signaled empty and ready to accept another value.

    In the latter (TAKEC) version of the opcode the operation is conditioned
    on top bit of operand #2 being set.
    '''
    TAKE   = 0xa0
    TAKEC  = 0xa1

    '''
    Read value from I/O port (w/o signaling)

    The port is selected by index in top 8 bits of operand #3. The read does
    not affect the port's adjacent full/empty signaling.
    '''
    PEEK   = 0xa2

    '''
    Write value to I/O port (w/ signaling)

    The operand #1 will be written to I/O port selected by index in top 8 bits
    of operand #3. Once the write is done, the port is signaled full and
    ready to pass on its value to a peripheral or another LEAP routine.

    In the latter (PUTC) version of the opcode the operation is conditioned
    on top bit of operand #2 being set.
    '''
    PUT    = 0xa4
    PUTC   = 0xa5

    '''
    Write value to I/O port (w/o signaling)

    The operand #1 will be written to I/O port selected by index in top 8 bits
    of operand #3. The write does not affect the port's adjacent full/empty
    signaling.
    '''
    UPDATE = 0xa6

    # These were the side effect opcodes. Pardon the interruption and enjoy
    # more of the pure opcodes that follow below.
    # ---

    # Truncating counterparts of the 0x1c0..0x1d8 float opcodes
    FADD_T         = 0xc0
    FADD_ABS_T     = 0xc1
    FADD_DIV2_T    = 0xc2
    FSUB_T         = 0xc3
    FSUB_ABS_T     = 0xc4
    FSUB_DIV2_T    = 0xc5
    FMULT_T        = 0xc6
    FMULTACC_T     = 0xc7
    FMULTSUB_REV_T = 0xc8
    FCOPYSIGN      = 0xc9

    # Approximate hardware math functions (unmodelled, see exec_1inst)
    FRECIP  = 0xca
    FRSQRT  = 0xcb
    FLOG2   = 0xcc
    FEXP2   = 0xcd
    FSIN    = 0xce
    FCOS    = 0xcf

    FMULT_NEG_T     = 0xd6
    FMULTACC_NEG_T  = 0xd7
    FMULTSUB_T      = 0xd8
    FCOPYSIGN_NEG   = 0xd9

    FCMP    = 0xe0
    FCMP2   = 0xe1
    FCMP_NE = 0xe2
    FMIN    = 0xe3
    FMAX    = 0xe4
    FMUX    = 0xe5
    FEXP_EXTRACT  = 0xe6
    FMANT_EXTRACT = 0xe7
    F32_MAG_ENCODE = 0xe8
    FMEDIAN = 0xe9
    F2I_TRUNC = 0xea
    F2I_FLOOR = 0xeb
    F2I_ROUND = 0xec
    F32_FMT = 0xed
    F32_FMT_FLOOR = 0xee
    F32_FMT_ROUND = 0xef
    FQUANT_TRUNC = 0xf0
    FQUANT_FLOOR = 0xf1
    FQUANT_ROUND = 0xf2
    FMIN2 = 0xf3
    FMAX2 = 0xf4
    FMUX2 = 0xf5
    FMAX3 = 0xf6
    FMUX3 = 0xf7
    FMEDIAN2 = 0xf8
    FMEDIAN3 = 0xf9
    FMEDIAN4 = 0xfa
    FMEDIAN5 = 0xfb
    FMEDIAN6 = 0xfc
    FMEDIAN7 = 0xfd
    FMEDIAN8 = 0xfe
    FMEDIAN9 = 0xff

    # sample bad input: fff287df + 45108c24
    FADD      = 0x1c0
    FADD_ABS  = 0x1c1
    FADD_DIV2 = 0x1c2
    FSUB      = 0x1c3
    FSUB_ABS  = 0x1c4
    FSUB_DIV2 = 0x1c5

    # TODO: join into opcodes with flags
    FMULT          = 0x1c6
    FMULTACC       = 0x1c7
    FMULTSUB_REV   = 0x1c8
    FCOPYSIGN_HI   = 0x1c9
    FMULT_NEG      = 0x1d6
    FMULTACC_NEG   = 0x1d7
    FMULTSUB       = 0x1d8
    FCOPYSIGN_NEG_HI = 0x1d9

    # Mirrors of the approximate math functions above
    FRECIP_HI = 0x1ca
    FRSQRT_HI = 0x1cb
    FLOG2_HI  = 0x1cc
    FEXP2_HI  = 0x1cd
    FSIN_HI   = 0x1ce
    FCOS_HI   = 0x1cf

    # High-byte aliases: 0x1e0..0x1ff alias low-byte 0xe0..0xff

    MULT31 = 0x2e0 # <- appears equivalent to FRACMULT
    # ...
    MULT0  = 0x2ff

class Float:
    def __init__(self, exp, prec):
        self.exp, self.prec = exp, prec

    @classmethod
    def decode(self, val):
        sign = -1 if (val >> 31) else 1
        raw_exp = (val >> 23) & 0xff
        if raw_exp == 0xff:
            return Float(
                127, sign * ~(-1 << 24)
            )
        exp = raw_exp - 127
        prec = (1 << 23) | (val & ~(-1 << 23))
        if exp == -127:
            prec &= ~1 << 23
            exp = -126
        return Float(
            exp, prec * sign
        )

    @classmethod
    def inf(self, sign):
        return Float(
            127, ~(-1 << 24) * sign
        )

    def mul(self, other, truncate=False):
        return Float(
            self.exp + other.exp - 23,
            self.prec * other.prec
        ).normalized(truncate)

    def __mul__(self, other):
        #if self.is_inf or other.is_inf:
        #    return Float.inf(self.sign * other.sign)
        return self.mul(other)

    @property
    def is_inf(self):
        return (self.exp >= 127) \
            or (self.exp == 127 and self.prec * self.sign == ~(-1 << 24))

    @property
    def sign(self):
        return +1 if self.prec >= 0 else -1

    def with_exp(self, texp):
        if texp > self.exp:
            return Float(texp, self.prec >> (texp - self.exp))
        else:
            return Float(texp, self.prec << (self.exp - texp))

    @classmethod
    def with_common_exp(self, a, b):
        common = min(a.exp, b.exp)
        return a.with_exp(common), b.with_exp(common)

    def __sub__(self, other):
        a, b = Float.with_common_exp(self, other)
        return Float(a.exp, a.prec - b.prec)

    def __add__(self, other):
        a, b = Float.with_common_exp(self, other)
        return Float(a.exp, a.prec + b.prec)

    def __gt__(self, other):
        a, b = Float.with_common_exp(self, other)
        return a.prec > b.prec

    def normalize(self, truncate=False):
        if self.prec == 0:
            self.exp = -126
            return
        sign = self.sign
        prec = self.prec * sign
        shiftdown = max(prec.bit_length() - 24, 0)
        if shiftdown:
            half = 1 << (shiftdown - 1)
            rem = prec & ((1 << shiftdown) - 1)
            prec >>= shiftdown
            if not truncate and (rem > half or (rem == half and (prec & 1))):
                prec += 1
            self.exp += shiftdown
        if prec >= (1 << 24):
            prec >>= 1
            self.exp += 1
        self.prec = sign * prec

        if self.exp > 127:
            self.exp = 127
            self.prec = sign * ~(-1 << 24)
            return

        while abs(self.prec) >> 23 == 0 \
                and self.exp > -126:
            self.exp -= 1
            self.prec <<= 1

        while self.exp < -126:
            self.exp += 1
            self.prec >>= 1

        if abs(self.prec) < (1 << 23):
            assert self.exp == -126
            self.prec = 0

    def normalized(self, truncate=False):
        ret = Float(self.exp, self.prec)
        ret.normalize(truncate)
        return ret

    def abs(self):
        return Float(self.exp, self.prec * self.sign)

    def encode(self):
        abs_prec = self.prec * self.sign
        exp = self.exp
        if abs_prec == 0:
            exp = -127
        signbit = self.sign == -1
        return signbit << 31 | exp + 127 << 23 | (abs_prec & ~(-1 << 23))

def s32(val):
    return val - (0x1_0000_0000 if (val & 0x8000_0000) else 0)

def fmt_s32(val):
    return val & 0xffff_ffff

def s32_clamp(val):
    return min(max(val, -0x8000_0000), 0x7fff_ffff)

def f32_from_int(val):
    if val == 0:
        return 0
    sign = -1 if val < 0 else 1
    mag = abs(val)
    exp = mag.bit_length() - 1
    prec = mag << (24 - mag.bit_length())
    return Float(exp, sign * prec).encode()

def f32_from_scaled_int(q, exp2, sign):
    if q == 0:
        return 0
    b = q.bit_length()
    if b > 24:
        sh = b - 24
        rem = q & ((1 << sh) - 1)
        q >>= sh
        half = 1 << (sh - 1)
        if rem > half or (rem == half and (q & 1)):
            q += 1
        exp = exp2 + b - 1
        if q >= (1 << 24):
            q >>= 1
            exp += 1
    else:
        q <<= 24 - b
        exp = exp2 + b - 1
    return Float(exp, sign * q).normalized().encode()

def f32_fmt(op2, op3, mode):
    x = s32(op3)
    exp = (s32(op2) >> 24) - 8
    if x == 0:
        return 0
    sh = max(abs(x).bit_length() - 24, 0)
    if sh:
        if mode == 'trunc':
            q = x >> sh if x >= 0 else -((-x) >> sh)
        elif mode == 'floor':
            q = x >> sh
        else:
            sign = 1 if x >= 0 else -1
            m = abs(x)
            q = m >> sh
            half = 1 << (sh - 1)
            if m & ((1 << sh) - 1) >= half:
                q += 1
            q *= sign
    else:
        q = x
    return Float(exp + sh, q).normalized().encode()

def f2i_scaled(op2, op3, mode):
    k = (s32(op2) >> 24) + 31
    f = Float.decode(op3)
    if f.prec == 0:
        return 0
    sign = 1 if f.prec > 0 else -1
    m = abs(f.prec)
    exp = f.exp + k - 23
    if exp >= 0:
        q = m << exp
        rem = 0
    else:
        sh = -exp
        if sh >= m.bit_length():
            q = 0
            rem = m
        else:
            q = m >> sh
            rem = m & ((1 << sh) - 1)
    if mode == 'floor':
        if sign < 0 and rem:
            q += 1
    elif mode == 'round' and exp < 0:
        half = 1 << (-exp - 1)
        if rem > half or rem == half:
            q += 1
    if sign < 0:
        q = -q
    return fmt_s32(min(max(q, -0x8000_0000), 0x7fff_ffff))

def quantize_float(op2, op3, mode):
    s = s32(op2) >> 24
    f = Float.decode(op3)
    if f.prec == 0:
        return 0
    sign = 1 if f.prec > 0 else -1
    m = abs(f.prec)
    e = f.exp - 23 - s
    if e >= 0:
        q = m << e
        rem = 0
    else:
        sh = -e
        if sh >= m.bit_length():
            q = 0
            rem = m
        else:
            q = m >> sh
            rem = m & ((1 << sh) - 1)
    if mode == 'floor':
        if sign < 0 and rem:
            q += 1
    elif mode == 'round' and e < 0:
        half = 1 << (-e - 1)
        if rem > half or rem == half:
            q += 1
    return f32_from_scaled_int(q, s, sign)

def exec_1inst(ctx, inst):
    i0, i1, i2, i3 = inst
    banks = [ctx.bank0, ctx.bank1, ctx.bank2, ctx.bank3]

    i0_fields = GeneralInstr(i0)

    print(i0_fields)

    # fetch operands
    b1 = ctx.bank1[i1] if i1 < len(ctx.bank1) else 0
    b2 = ctx.bank2[i2] if i2 < len(ctx.bank2) else 0
    b3 = ctx.bank3[i3] if i3 < len(ctx.bank3) else 0
    bank_ops = [0, b1, b2, b3]
    op1 = bank_ops[i0_fields.OP1BANK]
    op2 = bank_ops[i0_fields.OP2BANK]
    op3 = bank_ops[i0_fields.OP3BANK]

    # get opcode
    opcode = i0_fields.OPCODE2 << 8 | i0_fields.OPCODE1
    truncate = False

    if 0x100 <= opcode <= 0x19f:
        opcode -= 0x100
    elif 0x1e0 <= opcode <= 0x1ff:
        opcode -= 0x100

    if opcode in (Opcode.FMUX2, Opcode.FMUX3):
        opcode = Opcode.FMUX
    elif 0x0da <= opcode <= 0x0df or 0x1da <= opcode <= 0x1df:
        opcode = Opcode.ZERO
    elif Opcode.FADD_T <= opcode <= Opcode.FMULTACC_T:
        truncate = True
        opcode = opcode + (Opcode.FADD - Opcode.FADD_T)
    elif opcode == Opcode.FMULTSUB_REV_T:
        truncate = True
        opcode = Opcode.FMULTSUB_REV
    elif Opcode.FMULT_NEG_T <= opcode <= Opcode.FMULTSUB_T:
        truncate = True
        opcode = opcode + (Opcode.FMULT_NEG - Opcode.FMULT_NEG_T)

    out = None

    if opcode <= 0x7f:
        shift = 31 - (opcode & 0x1f)
        mode = (opcode >> 5) & 3
        product = s32_clamp(s32(op2) * s32(op3) >> shift)
        if mode == 0:
            res = product
        elif mode == 1:
            res = s32_clamp(s32(op1) + product)
        elif mode == 2:
            res = s32_clamp(product - s32(op1))
        else:
            res = s32_clamp(s32(op1) - product)
        out = fmt_s32(res)
    elif opcode == Opcode.ADD:
        out = fmt_s32(s32_clamp(s32(op2) + s32(op1)))
    elif opcode == Opcode.ADD_DIV2:
        inm = (s32(op2) + s32(op1)) // 2
        out = fmt_s32(inm)
    elif opcode == Opcode.SUB:
        out = fmt_s32(s32_clamp(s32(op2) - s32(op1)))
    elif opcode == Opcode.SUB_DIV2:
        out = fmt_s32((s32(op2) - s32(op1)) // 2)
    elif opcode == Opcode.ADD_UNS:
        out = (op1 + op2) & ~(-1 << 32)
    elif opcode == Opcode.ABS:
        inm = s32(op1)
        if inm < 0:
            inm = min(-inm, 0x7fff_ffff)
        out = fmt_s32(inm)
    elif opcode == Opcode.MAX:
        out = fmt_s32(max(s32(op1), s32(op2)))
    elif opcode == Opcode.MIN:
        out = fmt_s32(min(s32(op1), s32(op2)))
    elif opcode == Opcode.AND:
        out = op1 & op2
    elif opcode == Opcode.OR:
        out = op1 | op2
    elif opcode == Opcode.XOR:
        out = op1 ^ op2
    elif opcode == Opcode.CLR:
        out = ~op1 & op2
    elif opcode in [Opcode.ZERO, Opcode.ZERO2, Opcode.ZERO3, Opcode.ZERO4]:
        out = 0
    elif opcode in [Opcode.ADD2, Opcode.ADD3, Opcode.ADD4]:
        out = (op1 + op2) & 0x7fff_ffff
    elif opcode == Opcode.MUX:
        if op3 & 0x8000_0000:
            out = op2
        else:
            out = op1
    elif opcode == Opcode.CLAMP:
        points = [s32(op1), s32(op2), s32(op3)]
        points.sort()
        out = fmt_s32(points[1])
    elif opcode == Opcode.ROT:
        out = ~(-1 << 32) & (op1 << 1 | op1 >> 31)
    elif opcode >= Opcode.PDM1 and opcode <= Opcode.PDM6:
        FILTER_COEFFS = [
            [64, 256, 640, 1280, 1984, 2560, 2816, 2560, 1984, 1280, 640, 256, 64],
            [16, 80, 240, 560, 1040, 1616, 2160, 2480, 2480, 2160, 1616, 1040, 560, 240,
             80, 16],
            [256, 1024, 2560, 4096, 4864, 4096, 2560, 1024, 256],
            [128, 640, 1920, 3840, 5760, 6528, 5760, 3840, 1920, 640, 128],
            [32, 128, 320, 640, 1120, 1664, 2176, 2560, 2720, 2560, 2176, 1664, 1120, 640,
             320, 128, 32],
            [8, 40, 120, 280, 560, 968, 1480, 2040, 2560, 2920, 3048, 2920, 2560, 2040,
             1480, 968, 560, 280, 120, 40, 8]
        ]
        kind = opcode - Opcode.PDM1
        coeffs = FILTER_COEFFS[kind]
        ratio = [ 4, 4, 3, 3, 5, 5 ][kind]
        op1_shiftbits = [ 2, 2, 3, 3, 2, 2][kind]
        shift = (op1 << op1_shiftbits >> 32) * ratio
        out = fmt_s32(sum([
            coeff * (1 if ((op2 << shift << i >> 31) & 1) else -1)
            for i, coeff in enumerate(coeffs)
        ]) << 16)
    elif opcode == Opcode.CMP:
        out = (s32(op1) > s32(op2)) << 31
    elif opcode == Opcode.CMP2:
        out = (s32(op1) >= s32(op2)) << 31
    elif opcode == Opcode.EQ:
        out = (op1 == op2) << 31
    elif opcode == Opcode.SUB2:
        out = (-op1 + op2) & 0x7fff_ffff
    elif opcode in [Opcode.FCMP, Opcode.FCMP2]:
        a, b = Float.with_common_exp(Float.decode(op2), Float.decode(op1))
        if a.prec > b.prec or (opcode == Opcode.FCMP and a.prec == b.prec):
            res = Float(23, 1)
        else:
            res = Float(23, -1)
        out = res.normalized().encode()
    elif opcode == Opcode.FMUX:
        if op3 & 0x8000_0000:
            out = Float.decode(op2).normalized().encode()
        else:
            out = Float.decode(op1).normalized().encode()
    elif opcode == Opcode.F32_MAG_ENCODE:
        sg = op3 >> 31
        mag = abs(s32(op3))
        out = (sg << 31) | ((sg ^ 1) << 30) | ((mag & 0x7fffff) << 7)
    elif opcode in (Opcode.F2I_TRUNC, Opcode.F2I_FLOOR, Opcode.F2I_ROUND):
        mode = ('trunc', 'floor', 'round')[opcode - Opcode.F2I_TRUNC]
        out = f2i_scaled(op2, op3, mode)
    elif opcode in (Opcode.FQUANT_TRUNC, Opcode.FQUANT_FLOOR,
                    Opcode.FQUANT_ROUND):
        mode = ('trunc', 'floor', 'round')[opcode - Opcode.FQUANT_TRUNC]
        out = quantize_float(op2, op3, mode)
    elif opcode in (Opcode.F32_FMT, Opcode.F32_FMT_FLOOR,
                    Opcode.F32_FMT_ROUND):
        mode = 'trunc' if opcode == Opcode.F32_FMT else \
               ('floor' if opcode == Opcode.F32_FMT_FLOOR else 'round')
        out = f32_fmt(op2, op3, mode)
    elif opcode == Opcode.FCMP_NE:
        a, b = Float.with_common_exp(Float.decode(op1), Float.decode(op2))
        res = Float(23, -1 if a.prec == b.prec else 1)
        out = res.normalized().encode()
    elif opcode in (Opcode.FMIN, Opcode.FMAX, Opcode.FMIN2, Opcode.FMAX2,
                    Opcode.FMAX3):
        f1 = Float.decode(op1)
        f2 = Float.decode(op2)
        if opcode in (Opcode.FMAX, Opcode.FMAX2, Opcode.FMAX3):
            sel = f1 if f1 > f2 else f2
        else:
            sel = f1 if f2 > f1 else f2
        out = sel.normalized().encode()
    elif opcode == Opcode.FEXP_EXTRACT:
        out = f32_from_int(Float.decode(op3).exp)
    elif opcode == Opcode.FMANT_EXTRACT:
        out = Float(-1, Float.decode(op3).prec).encode()
    elif opcode == Opcode.FMEDIAN or Opcode.FMEDIAN2 <= opcode <= Opcode.FMEDIAN9:
        vals = [Float.decode(op1), Float.decode(op2), Float.decode(op3)]
        if vals[0] > vals[1]:
            vals[0], vals[1] = vals[1], vals[0]
        if vals[1] > vals[2]:
            vals[1], vals[2] = vals[2], vals[1]
        if vals[0] > vals[1]:
            vals[0], vals[1] = vals[1], vals[0]
        out = vals[1].normalized().encode()
    elif opcode in (Opcode.FCOPYSIGN, Opcode.FCOPYSIGN_HI,
                    Opcode.FCOPYSIGN_NEG, Opcode.FCOPYSIGN_NEG_HI):
        f2 = Float.decode(op2)
        f3 = Float.decode(op3)
        mag = Float(f2.exp, abs(f2.prec)).normalized()
        sign = -f3.sign if opcode in (Opcode.FCOPYSIGN_NEG,
                                      Opcode.FCOPYSIGN_NEG_HI) else f3.sign
        out = Float(mag.exp, mag.prec * sign).encode()
    elif opcode == Opcode.FADD:
        out = (Float.decode(op1) + Float.decode(op2)).normalized(truncate).encode()
    elif opcode == Opcode.FADD_ABS:
        out = (Float.decode(op1) + Float.decode(op2)).abs().normalized(truncate).encode()
    elif opcode == Opcode.FADD_DIV2:
        out = (Float.decode(op1) + Float.decode(op2)).mul(Float(22, 1), truncate).normalized(truncate).encode()
    elif opcode == Opcode.FSUB:
        out = (Float.decode(op2) - Float.decode(op1)).normalized(truncate).encode()
    elif opcode == Opcode.FSUB_ABS:
        out = (Float.decode(op2) - Float.decode(op1)).abs().normalized(truncate).encode()
    elif opcode == Opcode.FSUB_DIV2:
        out = (Float.decode(op2) - Float.decode(op1)).mul(Float(22, 1), truncate).normalized(truncate).encode()
    elif opcode in [Opcode.FMULT, Opcode.FMULT_NEG]:
        res = Float.decode(op2).mul(Float.decode(op3), truncate)
        if opcode == Opcode.FMULT_NEG:
            res = Float(res.exp, -res.prec)
        out = res.normalized(truncate).encode()
    elif opcode in [Opcode.FMULTACC, Opcode.FMULTACC_NEG]:
        res = Float.decode(op2).mul(Float.decode(op3), truncate) + Float.decode(op1)
        if opcode == Opcode.FMULTACC_NEG:
            res = Float(res.exp, -res.prec)
        out = res.normalized(truncate).encode()
    elif opcode == Opcode.FMULTSUB:
        res = Float.decode(op2).mul(Float.decode(op3), truncate)
        out = (Float.decode(op1) - res).normalized(truncate).encode()
    elif opcode == Opcode.FMULTSUB_REV:
        res = Float.decode(op2).mul(Float.decode(op3), truncate) - Float.decode(op1)
        out = res.normalized(truncate).encode()
    elif opcode >= Opcode.MULT31 and opcode <= Opcode.MULT0:
        shift = Opcode.MULT0 - opcode
        out = fmt_s32(s32(op2) * s32(op3) >> shift)
    else:
        # Unmodelled approximate hardware math functions on op3:
        #   FRECIP / FRECIP_HI: sign(op3) / |x|   (max finite on zero)
        #   FRSQRT / FRSQRT_HI: 1 / sqrt(|x|)     (max finite on zero)
        #   FLOG2 / FLOG2_HI: log2(|x|)           (toward-zero float result)
        #   FEXP2 / FEXP2_HI: 2 ** x              (overflow to max finite, underflow to 0)
        #   FSIN / FSIN_HI: sin(pi * x)
        #   FCOS / FCOS_HI: cos(pi * x)
        # Their exact low-bit rounding/approximation behavior is not yet
        # modeled; these are left unimplemented rather than overfitting the
        # test corpus.
        raise NotImplementedError()

    if out is not None:
        if i0_fields.OUTBANK == 1:
            ctx.bank1[i0_fields.OUTADDR] = out
    
        if i0_fields.OUTBANK == 2:
            ctx.bank2[i0_fields.OUTADDR] = out
    
        if i0_fields.OUTBANK == 3:
            ctx.bank3[i0_fields.OUTADDR] = out

    return ctx

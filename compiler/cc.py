"""C compiler written in the DSL of entry/dsl.py. See compiler.md."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "entry"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vm"))
from dsl import Array, push, pop, reset_globals, strlen, char_at, substr, concat, index_of, code_of, length, halt  # noqa: E402,F401
from opcodes import OPCODE  # noqa: E402
from isa import FORMAT  # noqa: E402
from runtime import fail, start_program, fres, fadd, fsub, fmul, ftoi, parse_float, fdiv_to  # noqa: E402,F401
from runtime import date_year, date_month, date_day, date_hour, date_minute, date_second  # noqa: E402,F401
from headers import HEADER_NAMES, HEADER_WIDTH, HEADER_LINES, HEADER_FIRST, HEADER_LAST, NHEADERS  # noqa: E402
from headers import PROTO_NAMES, PROTO_TEXTS  # noqa: E402

# ---------------------------------------------------------------------------
# Constants

T_EOF, T_NUM, T_ID, T_STR = 0, 1, 2, 3
T_INC, T_DEC, T_EQ, T_NE, T_LE, T_GE, T_ANDAND, T_OROR, T_SHL, T_SHR = range(256, 266)
T_ADDA, T_SUBA, T_MULA, T_DIVA, T_MODA, T_ANDA, T_ORA, T_XORA, T_SHLA, T_SHRA = range(266, 276)
T_ARROW, T_ELLIPSIS, T_VA_LIST, T_THREAD_LOCAL = 276, 277, 278, 279

KW_LIST = ["auto", "break", "case", "char", "const", "continue", "default", "do", "double", "else",
           "enum", "extern", "float", "for", "goto", "if", "inline", "int", "long", "register",
           "restrict", "return", "short", "signed", "sizeof", "static", "struct", "switch",
           "typedef", "union", "unsigned", "void", "volatile", "while", "_Bool", "_Alignas", "_Alignof",
           "_Noreturn"]
KW_BASE = 300
KW_WIDTH = 11         # "|" + keyword padded to 10 characters; keywords have at most 9
KEYWORDS = "".join("|" + k.ljust(KW_WIDTH - 1) for k in KW_LIST)
K = {k: KW_BASE + i for i, k in enumerate(KW_LIST)}
K_AUTO, K_BREAK, K_CHAR, K_CONST, K_CONTINUE = K["auto"], K["break"], K["char"], K["const"], K["continue"]
K_DO, K_ELSE, K_FOR, K_IF, K_INT, K_LONG = K["do"], K["else"], K["for"], K["if"], K["int"], K["long"]
K_REGISTER, K_RETURN, K_SHORT, K_SIGNED, K_SIZEOF = K["register"], K["return"], K["short"], K["signed"], K["sizeof"]
K_UNSIGNED, K_VOID, K_VOLATILE, K_WHILE = K["unsigned"], K["void"], K["volatile"], K["while"]
K_SWITCH, K_CASE, K_DEFAULT, K_GOTO, K_ENUM = K["switch"], K["case"], K["default"], K["goto"], K["enum"]
K_TYPEDEF, K_STATIC, K_EXTERN, K_INLINE, K_RESTRICT = K["typedef"], K["static"], K["extern"], K["inline"], K["restrict"]
K_STRUCT, K_UNION = K["struct"], K["union"]
K_BOOL, K_ALIGNAS, K_ALIGNOF, K_NORETURN = K["_Bool"], K["_Alignas"], K["_Alignof"], K["_Noreturn"]
K_FLOAT, K_DOUBLE = K["float"], K["double"]
TOKEN_LIMIT = 400

SPACES = " " * 70
LINE_END = "\n\n\n"   # appended to each line so lookahead never runs past the string
NAME_WIDTH = 65       # "|" + name padded to 64 characters; names keep 63 significant characters

# types
TK_INT, TK_CHAR, TK_VOID, TK_PTR, TK_ARRAY, TK_FUNC, TK_UINT, TK_STRUCT, TK_UNION, TK_BOOL, TK_DOUBLE = range(1, 12)
TK_LLONG, TK_ULLONG = 12, 13
TY_INT, TY_CHAR, TY_VOID, TY_UINT, TY_BOOL, TY_DOUBLE, TY_LLONG, TY_ULLONG = 1, 2, 3, 4, 5, 6, 7, 8
# distinct types sharing the kind (and so the code) of int, char, unsigned or double
TY_SHORT, TY_LONG, TY_SCHAR, TY_UCHAR, TY_USHORT, TY_ULONG, TY_FLOAT, TY_LDOUBLE = 9, 10, 11, 12, 13, 14, 15, 16
TY_ENUM = -1                 # specifiers(): an enum specifier, int once read
TWO32 = 4294967296
INT_MAX = 2147483647
TYPE_LIMIT = 4000
VARIADIC = 1000       # added to the parameter count of a variadic function type
# expression descriptor kinds
E_CONST, E_LOCAL, E_TEMP, E_GLOBAL, E_CMP, E_VOID, E_DEREF, E_FRAME, E_REG, E_FUNC, E_PAIR, E_BITF = range(1, 13)
# global symbol kinds
G_VAR, G_FUNC, G_SYSCALL, G_TYPEDEF, G_CONST, G_TAG, G_LAZY, G_EXTARR = 1, 2, 3, 4, 5, 6, 7, 8
# G_LAZY: header prototype not read yet; G_EXTARR: array of unknown size, its address in the cell at the value
# local symbol kinds (local_reg holds the register, the constant's value or the global symbol)
L_VAR, L_TYPEDEF, L_CONST, L_GLOBAL, L_TAG = 0, 1, 2, 3, 4
# storage classes
S_NONE, S_TYPEDEF, S_STATIC, S_EXTERN = 0, 1, 2, 3
IT_BUF, IT_CL, IT_REG, IT_MEM = 1, 2, 3, 4   # initializer targets
# declarator operations
D_PTR, D_ARRAY, D_FUNC = 1, 2, 3
# operator kinds in op_kind
O_ARITH, O_CMP, O_LOGIC = 1, 2, 3
# condition codes; cond_op is indexed by form * 6 + code + 1
C_EQ, C_NE, C_LT, C_LE, C_GT, C_GE = range(6)
F_SET, F_SETI, F_BR, F_BRI = range(4)
# character classes in char_class (indexed by code + 1)
CL_DIGIT, CL_ALPHA, CL_SPACE = 1, 2, 3

OP_LI, OP_LEA, OP_LW, OP_SW, OP_LWG, OP_SWG = (
    OPCODE["LI"], OPCODE["LEA"], OPCODE["LW"], OPCODE["SW"], OPCODE["LWG"], OPCODE["SWG"])
OP_J, OP_CALL, OP_CALLR, OP_RET, OP_SYS = OPCODE["J"], OPCODE["CALL"], OPCODE["CALLR"], OPCODE["RET"], OPCODE["SYS"]
OP_ADDUI, OP_SEXT, OP_MULUI, OP_XORUI = OPCODE["ADDUI"], OPCODE["SEXT"], OPCODE["MULUI"], OPCODE["XORUI"]
OP_SNEI, OP_MV, OP_FTOI = OPCODE["SNEI"], OPCODE["MV"], OPCODE["FTOI"]
OP_ADDU, OP_SUBU, OP_SLT, OP_SEQ, OP_MUL, OP_SRI = (
    OPCODE["ADDU"], OPCODE["SUBU"], OPCODE["SLT"], OPCODE["SEQ"], OPCODE["MUL"], OPCODE["SRI"])
OP_ANDU, OP_ORU, OP_XORU = OPCODE["ANDU"], OPCODE["ORU"], OPCODE["XORU"]
OP_ANDUI, OP_SLLUI = OPCODE["ANDUI"], OPCODE["SLLUI"]
F_OPS = {43: OPCODE["FADD"], 45: OPCODE["FSUB"], 42: OPCODE["FMUL"], 47: OPCODE["FDIV"]}
OP_ADD, OP_ADDI, OP_MULI, OP_DIVI, OP_XORI, OP_SEQI = (
    OPCODE["ADD"], OPCODE["ADDI"], OPCODE["MULI"], OPCODE["DIVI"], OPCODE["XORI"], OPCODE["SEQI"])
OP_BEQI, OP_BNEI = OPCODE["BEQI"], OPCODE["BNEI"]
SYS_EXIT, SYS_PUTC, SYS_GETC, SYS_SBRK = 0, 1, 2, 3
STUB_LEN = 2                 # CALL main, 0 / SYS EXIT, 0
# registers an instruction uses, by opcode: 1 A, 2 B, 4 C, 8 A + 1 (CALL link), 16 A + 2 (SYS argument)
# preprocessor
IN_SOURCE, IN_HEADER, IN_MACRO = 0, 1, 2   # kinds of input
INPUT_LIMIT = 64          # nested #include and macro expansions
MACRO_LIMIT = 500
ARG_LIMIT = 256           # macro arguments of all the calls being expanded
PARAM_WIDTH = 65          # "|" + macro parameter name padded to 64 characters
DIRECTIVES = "|include|define|undef|if|ifdef|ifndef|elif|else|endif|error|pragma|line|"
D_INCLUDE, D_DEFINE, D_UNDEF, D_IF, D_IFDEF, D_IFNDEF, D_ELIF, D_ELSE, D_ENDIF, D_ERROR, D_PRAGMA, D_LINE = (
    DIRECTIVES.index("|" + d + "|") + 1
    for d in ["include", "define", "undef", "if", "ifdef", "ifndef", "elif", "else", "endif", "error", "pragma", "line"])
COND_LIMIT = 64
C_TAKING, C_WAITING, C_DONE = 0, 1, 2      # conditional group states: reading, skipping before a true branch, skipping after one
FILE_NAME = "main.c"

REG_MASK_BY_FORMAT = {"R": 7, "I": 3, "R2": 3, "LI": 1, "MEM": 3, "ABS": 1, "BR": 3, "BI": 1, "J": 0,
                      "CALL": 8, "CALLR": 10, "RET": 1, "SYS": 16}

# ---------------------------------------------------------------------------
# Data

source = Array("source")
op = Array("op")
fa = Array("fa")
fb = Array("fb")
fc = Array("fc")
frame = Array("frame")       # frame size of the function starting at each code address
reg_mask = Array("reg_mask", values=[REG_MASK_BY_FORMAT[FORMAT[m]] for m in sorted(OPCODE, key=OPCODE.get)])
mem = Array("mem", 5000, 0)
output = Array("output")

char_class = Array("char_class", 128, 0)
is_spec = Array("is_spec", TOKEN_LIMIT, 0)
op_prec = Array("op_prec", TOKEN_LIMIT, 0)
op_kind = Array("op_kind", TOKEN_LIMIT, 0)
op_reg = Array("op_reg", TOKEN_LIMIT, 0)     # R-form opcode, or condition code for comparisons
op_imm = Array("op_imm", TOKEN_LIMIT, 0)     # I-form opcode
op_ureg = Array("op_ureg", TOKEN_LIMIT, 0)   # opcodes for unsigned operands
op_uimm = Array("op_uimm", TOKEN_LIMIT, 0)
cond_op = Array("cond_op", 24, 0)

ty_kind = Array("ty_kind", TYPE_LIMIT, 0)
ty_base = Array("ty_base", TYPE_LIMIT, 0)    # pointee, element or return type
ty_len = Array("ty_len", TYPE_LIMIT, 0)      # array length (-1 unknown) or parameter count
ty_size = Array("ty_size", TYPE_LIMIT, 0)
ty_ptr = Array("ty_ptr", TYPE_LIMIT, 0)      # cached pointer-to type
ty_params = Array("ty_params", TYPE_LIMIT, 0)  # function: first parameter type in fparam (0: unknown)
fparam = Array("fparam", 3000, 0)
ty_mfirst = Array("ty_mfirst", TYPE_LIMIT, 0)  # struct or union: its first member in memb_*
ty_mnames = Array("ty_mnames", TYPE_LIMIT, "")  # member names, as in the symbol tables
ty_qual = Array("ty_qual", TYPE_LIMIT, 0)    # qualifiers: 1 const, 2 volatile, 4 restrict
ty_unq = Array("ty_unq", TYPE_LIMIT, 0)      # qualified type: its unqualified type (0 for unqualified types)
ty_qlist = Array("ty_qlist", TYPE_LIMIT, 0)  # unqualified type: its first qualified version
ty_qnext = Array("ty_qnext", TYPE_LIMIT, 0)  # qualified type: the next qualified version of the same type
memb_type = Array("memb_type", 2000, 0)
memb_off = Array("memb_off", 2000, 0)
memb_bits = Array("memb_bits", 2000, 0)       # bit-field width, 0 for other members
memb_pos = Array("memb_pos", 2000, 0)         # bit-field position in its word
memb_anon = Array("memb_anon", 2000, 0)       # 1 for an anonymous struct or union member
ms_type = Array("ms_type", 500, 0)            # members of the definitions being read
ms_off = Array("ms_off", 500, 0)
ms_bits = Array("ms_bits", 500, 0)
ms_pos = Array("ms_pos", 500, 0)
ms_anon = Array("ms_anon", 500, 0)

local_reg = Array("local_reg", 1000, 0)
local_kind = Array("local_kind", 1000, 0)
local_regq = Array("local_regq", 1000, 0)    # 1 for a register variable
global_init = Array("global_init", 1000, 0)   # 1 when the variable has an initializer
case_val = Array("case_val", 500, 0)
case_hi = Array("case_hi", 500, 0)            # upper word of a long long case value
case_at = Array("case_at", 500, 0)
label_addr = Array("label_addr", 500, 0)
goto_at = Array("goto_at", 500, 0)
goto_label = Array("goto_label", 500, 0)
goto_line = Array("goto_line", 500, 0)
label_text = Array("label_text", 500, "")
local_type = Array("local_type", 1000, 0)
global_kind = Array("global_kind", 1000, 0)
global_value = Array("global_value", 1000, 0)
global_type = Array("global_type", 1000, 0)
fixup_at = Array("fixup_at", 1000, 0)
fixup_sym = Array("fixup_sym", 1000, 0)
break_at = Array("break_at", 500, 0)
continue_at = Array("continue_at", 500, 0)
dop_kind = Array("dop_kind", 200, 0)
dop_arg = Array("dop_arg", 200, 0)
dop_pool = Array("dop_pool", 200, 0)
tmp_kind = Array("tmp_kind", 200, 0)
tmp_arg = Array("tmp_arg", 200, 0)
tmp_pool = Array("tmp_pool", 200, 0)
param_name = Array("param_name", 500, "")
param_type = Array("param_type", 500, 0)
param_reg = Array("param_reg", 500, 0)      # 1 for a register parameter
init_buf = Array("init_buf", 5000, 0)
init_fsym = Array("init_fsym", 5000, 0)      # function symbol whose address init_buf holds, until it is linked
cl_buf = Array("cl_buf", 2000, 0)            # initializer of a compound literal at file scope
cl_fsym = Array("cl_fsym", 2000, 0)
init_mark = Array("init_mark", 5000, 0)      # 1 for the words of a run-time initializer that are set
dfix_addr = Array("dfix_addr", 1000, 0)      # data words that hold the address of a function
dfix_sym = Array("dfix_sym", 1000, 0)

in_line = Array("in_line", INPUT_LIMIT, "")      # saved input levels
in_pos = Array("in_pos", INPUT_LIMIT, 0)
in_len = Array("in_len", INPUT_LIMIT, 0)
in_kind_saved = Array("in_kind", INPUT_LIMIT, 0)
in_hline = Array("in_hline", INPUT_LIMIT, 0)
in_hlast = Array("in_hlast", INPUT_LIMIT, 0)
in_macro = Array("in_macro", INPUT_LIMIT, 0)
mac_body = Array("mac_body", MACRO_LIMIT, "")
mac_np = Array("mac_np", MACRO_LIMIT, 0)         # number of parameters, -1 for an object-like macro
mac_params = Array("mac_params", MACRO_LIMIT, "")
mac_var = Array("mac_var", MACRO_LIMIT, 0)        # 1 for a variadic macro
mac_active = Array("mac_active", MACRO_LIMIT, 0)  # 1 while its expansion is being read
arg_text = Array("arg_text", ARG_LIMIT, "")
cond_state = Array("cond_state", COND_LIMIT, 0)
cond_else = Array("cond_else", COND_LIMIT, 0)
hdr_text = Array("hdr_text", values=HEADER_LINES)
hdr_first = Array("hdr_first", values=HEADER_FIRST)
hdr_last = Array("hdr_last", values=HEADER_LAST)
hdr_done = Array("hdr_done", NHEADERS, 0)
proto_name = Array("proto_name", values=PROTO_NAMES)     # header prototypes, read when their name is used
proto_text = Array("proto_text", values=PROTO_TEXTS)

# precompiled library (see compiler.md): code length, data length, 1 while compiling the library itself
lib_info = Array("lib_info", values=[0, 0, 0, 0])   # code length, data length, 1 while compiling it, functions
lib_data = Array("lib_data")
lib_names = Array("lib_names", values=[""])
lib_values = Array("lib_values")             # data address of a variable, or -(function number)
LIST_LIMIT = 5000                            # items an Entry list can hold
LIB_CHUNK = 5000                             # the library code lists hold addresses 1..LIB_CHUNK; the *2 lists the rest
lib_op = Array("lib_op")
lib_fa = Array("lib_fa")
lib_fb = Array("lib_fb")
lib_fc = Array("lib_fc")
lib_frame = Array("lib_frame")
lib_rel = Array("lib_rel")                   # 1 for an LI whose immediate is a function address
lib_owner = Array("lib_owner")               # function number of each code address
lib_op2 = Array("lib_op2")
lib_fa2 = Array("lib_fa2")
lib_fb2 = Array("lib_fb2")
lib_fc2 = Array("lib_fc2")
lib_frame2 = Array("lib_frame2")
lib_rel2 = Array("lib_rel2")
lib_owner2 = Array("lib_owner2")
lib_fstart = Array("lib_fstart")             # first code address of each function
lib_flen = Array("lib_flen")
lib_dfirst = Array("lib_dfirst")             # the functions each function needs, itself included:
lib_dcount = Array("lib_dcount")             # lib_deps[lib_dfirst[f] …]
lib_deps = Array("lib_deps")
lib_need = Array("lib_need", 2000, 0)        # linking: 1 for the library functions the program needs
lib_pos = Array("lib_pos", 2000, 0)          # linking: their new first code address
is_target = Array("is_target", values=[1 if FORMAT[m] in ("J", "BR", "BI", "CALL") else 0
                                        for m in sorted(OPCODE, key=OPCODE.get)])
faddr_at = Array("faddr_at", 2000, 0)        # LI instructions holding a function address

# lexer state
nlines = 0
lno = 0
tsuffix_u = 0  # 1 when the last number token had a u suffix
init_pend = 0  # 1 when the current descriptor already holds the next initializer value
asg_result = 0  # 1 when the descriptor holds an assignment result in a local
painted = 0  # 1 while lexing a name marked with '`' (not to be expanded again)
ln = 0       # line number shown for the current logical line (#line moves it away from lno)
lshift = 0
line = ""
llen = 0
lpos = 1
tok = 0
tval = 0
tline = 0
tstrlen = 0
tstrtype = 0                 # element type of the string literal token
esc_ucn = 0                  # 1 when the escape just read was a universal character name
tunsigned = 0                # 1 when the number token has an unsigned type
tfloat = 0                   # 1 when the number token is a floating constant
twide = 0                    # 1 when the number token is a long long constant; thi holds its upper word
thi = 0
nlo = 0                      # number being read: lower and upper 32 bits
nhi = 0
wres_lo = 0                  # result of the w_* constant helpers
wres_hi = 0
wrem_lo = 0                  # remainder of w_udiv()
wrem_hi = 0
conv_k = 0                   # left operand after convert_left()
conv_v = 0
conv_h = 0
in_kind = 0
hline = 0
hlast = 0
cur_macro = 0
depth = 0
at_bol = 1
macro_names = ""
nmacro = 0
arg_top = 0                  # arguments in use: arg_text[1..arg_top]
text_pos = 0
cond_depth = 0
pp_mode = 0                  # 1 while reading the expression of #if or #elif
lazy_depth = 0               # input depth of the prototype being read by declare_lazy(), or 0
# symbols and types
local_names = ""
nlocal = 0
global_names = ""
nglobal = 0
nfixup = 0
nty = 0
ndop = 0
nparam = 0
last_pbase = 0
last_np = 0
last_pool = 0
nmemb = 0
nms = 0
nfparam = 0
plist_depth = 0
dtype = 0
storage = 0                  # storage class read by specifiers()
func_spec = 0                # 1 when specifiers() read inline or _Noreturn
spec_cv = 0                  # qualifiers read by base_specifiers()
reg_spec = 0                 # 1 when specifiers() read register
reg_lval = 0                 # 1 when the current lvalue is (a member of) a register variable
in_func = 0
cur_func = ""                # name of the function being compiled
it_kind = 0                  # where the initializer being read goes: IT_BUF, IT_CL, IT_REG or IT_MEM
it_base = 0                  # IT_REG: first register; IT_MEM: register holding the address
it_mark = 0                  # init_mark index before the first word of the object
mark_top = 0
comma_eaten = 0              # 1 when a list without braces stopped after reading a ','
ndfix = 0
nfaddr = 0
pending_name = ""            # member name a designator still has to find inside an anonymous member
last_knr = 0                 # 1 when the last parameter list was an identifier list
decl_depth = 0
own_set = 0                  # the parameter list right after the declared name (that of a definition)
own_pbase = 0
own_np = 0
own_knr = 0
nanon = 0
init_bits = 0                # bit-field code of the member being initialized, or 0
# switch and goto
ncase = 0
switch_first = 0             # cases of the innermost switch are switch_first + 1 .. ncase
switch_default = 0
switch_depth = 0
ucn_comment = 0              # 1 while ucn_line() is inside a block comment
power16 = Array("power16", values=[1, 16, 256, 4096, 65536, 1048576, 16777216, 268435456])
loop_depth = 0               # loops the current statement is inside
switch_type = 0              # promoted type of the controlling expression of the innermost switch
label_names = ""
nlabel = 0
ngoto = 0
# code generation state
nactive = 0
top = 0
frame_size = 0               # registers used so far by the current function
data_end = 0
nbreak = 0
ncontinue = 0
continue_target = 0
return_type = 0
# current expression descriptor: kind, value, extra (offset or comparison operand), type
ek = 0
ev = 0
ea = 0
eb = 0
eimm = 0
et = 0


# ---------------------------------------------------------------------------
# Errors and tables


def error(msg):
    fail(concat(concat("error: line ", tline), concat(": ", msg)))


def set_binary(t, prec, kind, rop, iop):
    op_prec[t + 1] = prec
    op_kind[t + 1] = kind
    op_reg[t + 1] = rop
    op_imm[t + 1] = iop
    op_ureg[t + 1] = rop
    op_uimm[t + 1] = iop


def set_unsigned(t, rop, iop):
    op_ureg[t + 1] = rop
    op_uimm[t + 1] = iop


def init_tables():
    global nty
    c = 48
    while c <= 57:
        char_class[c + 1] = CL_DIGIT
        c += 1
    c = 65
    while c <= 90:
        char_class[c + 1] = CL_ALPHA
        char_class[c + 33] = CL_ALPHA
        c += 1
    char_class[96] = CL_ALPHA
    char_class[37] = CL_ALPHA
    char_class[33] = CL_SPACE
    char_class[10] = CL_SPACE
    char_class[11] = CL_SPACE
    char_class[14] = CL_SPACE
    is_spec[K_INT + 1] = 1
    is_spec[K_INLINE + 1] = 1
    is_spec[K_ALIGNAS + 1] = 1
    is_spec[K_NORETURN + 1] = 1
    is_spec[K_RESTRICT + 1] = 1
    is_spec[T_VA_LIST + 1] = 1
    is_spec[T_THREAD_LOCAL + 1] = 1
    is_spec[K_CHAR + 1] = 1
    is_spec[K_VOID + 1] = 1
    is_spec[K_CONST + 1] = 1
    is_spec[K_VOLATILE + 1] = 1
    is_spec[K_SIGNED + 1] = 1
    is_spec[K_UNSIGNED + 1] = 1
    is_spec[K_SHORT + 1] = 1
    is_spec[K_LONG + 1] = 1
    is_spec[K_REGISTER + 1] = 1
    is_spec[K_AUTO + 1] = 1
    is_spec[K["static"] + 1] = 1
    is_spec[K["extern"] + 1] = 1
    is_spec[K["typedef"] + 1] = 1
    is_spec[K["struct"] + 1] = 1
    is_spec[K["union"] + 1] = 1
    is_spec[K["enum"] + 1] = 1
    is_spec[K["float"] + 1] = 1
    is_spec[K["double"] + 1] = 1
    is_spec[K["_Bool"] + 1] = 1
    set_binary(T_OROR, 1, O_LOGIC, 0, 0)
    set_binary(T_ANDAND, 2, O_LOGIC, 0, 0)
    set_binary(124, 3, O_ARITH, OPCODE["OR"], OPCODE["ORI"])
    set_binary(94, 4, O_ARITH, OPCODE["XOR"], OPCODE["XORI"])
    set_binary(38, 5, O_ARITH, OPCODE["AND"], OPCODE["ANDI"])
    set_binary(T_EQ, 6, O_CMP, C_EQ, 0)
    set_binary(T_NE, 6, O_CMP, C_NE, 0)
    set_binary(60, 7, O_CMP, C_LT, 0)
    set_binary(T_LE, 7, O_CMP, C_LE, 0)
    set_binary(62, 7, O_CMP, C_GT, 0)
    set_binary(T_GE, 7, O_CMP, C_GE, 0)
    set_binary(T_SHL, 8, O_ARITH, OPCODE["SLL"], OPCODE["SLLI"])
    set_binary(T_SHR, 8, O_ARITH, OPCODE["SR"], OPCODE["SRI"])
    set_binary(43, 9, O_ARITH, OPCODE["ADD"], OPCODE["ADDI"])
    set_binary(45, 9, O_ARITH, OPCODE["SUB"], OPCODE["SUBI"])
    set_binary(42, 10, O_ARITH, OPCODE["MUL"], OPCODE["MULI"])
    set_binary(47, 10, O_ARITH, OPCODE["DIV"], OPCODE["DIVI"])
    set_binary(37, 10, O_ARITH, OPCODE["REM"], OPCODE["REMI"])
    set_unsigned(43, OPCODE["ADDU"], OPCODE["ADDUI"])
    set_unsigned(45, OPCODE["SUBU"], OPCODE["SUBUI"])
    set_unsigned(42, OPCODE["MULU"], OPCODE["MULUI"])
    set_unsigned(38, OPCODE["ANDU"], OPCODE["ANDUI"])
    set_unsigned(124, OPCODE["ORU"], OPCODE["ORUI"])
    set_unsigned(94, OPCODE["XORU"], OPCODE["XORUI"])
    set_unsigned(T_SHL, OPCODE["SLLU"], OPCODE["SLLUI"])
    cond_op[1] = OPCODE["SEQ"]
    cond_op[2] = OPCODE["SNE"]
    cond_op[3] = OPCODE["SLT"]
    cond_op[4] = OPCODE["SLE"]
    cond_op[5] = OPCODE["SGT"]
    cond_op[6] = OPCODE["SGE"]
    cond_op[7] = OPCODE["SEQI"]
    cond_op[8] = OPCODE["SNEI"]
    cond_op[9] = OPCODE["SLTI"]
    cond_op[10] = OPCODE["SLEI"]
    cond_op[11] = OPCODE["SGTI"]
    cond_op[12] = OPCODE["SGEI"]
    cond_op[13] = OPCODE["BEQ"]
    cond_op[14] = OPCODE["BNE"]
    cond_op[15] = OPCODE["BLT"]
    cond_op[16] = OPCODE["BLE"]
    cond_op[17] = OPCODE["BGT"]
    cond_op[18] = OPCODE["BGE"]
    cond_op[19] = OPCODE["BEQI"]
    cond_op[20] = OPCODE["BNEI"]
    cond_op[21] = OPCODE["BLTI"]
    cond_op[22] = OPCODE["BLEI"]
    cond_op[23] = OPCODE["BGTI"]
    cond_op[24] = OPCODE["BGEI"]
    ty_kind[TY_INT] = TK_INT
    ty_size[TY_INT] = 1
    ty_kind[TY_CHAR] = TK_CHAR
    ty_size[TY_CHAR] = 1
    ty_kind[TY_VOID] = TK_VOID
    ty_kind[TY_UINT] = TK_UINT
    ty_size[TY_UINT] = 1
    ty_kind[TY_BOOL] = TK_BOOL
    ty_size[TY_BOOL] = 1
    ty_kind[TY_DOUBLE] = TK_DOUBLE
    ty_size[TY_DOUBLE] = 1
    ty_kind[TY_LLONG] = TK_LLONG
    ty_size[TY_LLONG] = 2
    ty_kind[TY_ULLONG] = TK_ULLONG
    ty_size[TY_ULLONG] = 2
    ty_kind[TY_SHORT] = TK_INT
    ty_kind[TY_LONG] = TK_INT
    ty_kind[TY_SCHAR] = TK_CHAR
    ty_kind[TY_UCHAR] = TK_UINT
    ty_kind[TY_USHORT] = TK_UINT
    ty_kind[TY_ULONG] = TK_UINT
    ty_kind[TY_FLOAT] = TK_DOUBLE
    ty_kind[TY_LDOUBLE] = TK_DOUBLE
    t = TY_SHORT
    while t <= TY_LDOUBLE:
        ty_size[t] = 1
        t += 1
    nty = TY_LDOUBLE


# ---------------------------------------------------------------------------
# Lexer


def push_input(text, kind, macro):
    global depth, line, llen, lpos, in_kind, cur_macro, at_bol
    if depth >= INPUT_LIMIT:
        error("#include or macro expansion nested too deeply")
    depth += 1
    in_line[depth] = line
    in_pos[depth] = lpos
    in_len[depth] = llen
    in_kind_saved[depth] = in_kind
    in_hline[depth] = hline
    in_hlast[depth] = hlast
    in_macro[depth] = cur_macro
    line = concat(text, LINE_END)
    llen = strlen(text)
    lpos = 1
    in_kind = kind
    cur_macro = macro
    if macro > 0:
        mac_active[macro] = 1
    if kind == IN_HEADER:
        at_bol = 1


def pop_input():
    global depth, line, llen, lpos, in_kind, hline, hlast, cur_macro
    if cur_macro > 0:
        mac_active[cur_macro] = 0
    line = in_line[depth]
    lpos = in_pos[depth]
    llen = in_len[depth]
    in_kind = in_kind_saved[depth]
    hline = in_hline[depth]
    hlast = in_hlast[depth]
    cur_macro = in_macro[depth]
    depth -= 1


def next_line():
    """Move to the next line of input; returns 0 at the end of the source."""
    global lno, line, llen, lpos, hline, at_bol, ln, tline
    while True:
        if in_kind == IN_MACRO:
            pop_input()
            if lpos <= llen:
                return 1
            continue
        if in_kind == IN_HEADER:
            hline += 1
            if hline <= hlast:
                llen = strlen(hdr_text[hline])
                line = concat(hdr_text[hline], LINE_END)
                lpos = 1
                at_bol = 1
                return 1
            pop_input()
            if lpos <= llen:
                return 1
            continue
        lno += 1
        lpos = 1
        at_bol = 1
        if lno > nlines:
            line = LINE_END
            llen = 0
            return 0
        text = physical_line(lno)
        ln = lno + lshift
        n = strlen(text)
        while n > 0 and lno < nlines and code_of(char_at(text, n)) == 92:
            if n == 1:
                text = ""
            else:
                text = substr(text, 1, n - 1)
            lno += 1
            rest = physical_line(lno)
            text = concat(text, rest)
            n = strlen(text)
        if index_of(text, "\\u") > 0 or index_of(text, "\\U") > 0:
            tline = ln
            text = ucn_line(text)
            n = strlen(text)
        llen = n
        line = concat(text, LINE_END)
        return 1


def ucn_line(t):
    """t with the universal character names outside literals and comments spelled $XXXXXXXX, an identifier
    character sequence."""
    global ucn_comment
    n = strlen(t)
    out = ""
    start = 1
    q = 0
    i = 1
    while i <= n:
        c = code_of(char_at(t, i))
        d = 0
        if i < n:
            d = code_of(char_at(t, i + 1))
        if ucn_comment == 1:
            if c == 42 and d == 47:
                ucn_comment = 0
                i += 1
        elif q != 0:
            if c == 92:
                i += 1
            elif c == q:
                q = 0
        elif c == 34 or c == 39:
            q = c
        elif c == 47 and d == 42:
            ucn_comment = 1
            i += 1
        elif c == 47 and d == 47:
            break
        elif c == 92 and (d == 117 or d == 85):
            w = 4
            if d == 85:
                w = 8
            if i + 1 + w > n:
                error("incomplete universal character name")
            v = 0
            k = 1
            while k <= w:
                h = hex_value(code_of(char_at(t, i + 1 + k)))
                if h < 0:
                    error("incomplete universal character name")
                v = v * 16 + h
                k += 1
            if (v < 160 and v != 36 and v != 64 and v != 96) or (v >= 55296 and v <= 57343) or v > 1114111:
                error("invalid universal character name")
            if i > start:
                out = concat(out, substr(t, start, i - 1))
            out = concat(out, "$")
            k = 7
            while k >= 0:
                h = v // power16[k + 1] % 16
                out = concat(out, char_at("0123456789ABCDEF", h + 1))
                k -= 1
            i += 2 + w
            start = i
            continue
        i += 1
    if start <= n:
        out = concat(out, substr(t, start, n))
    return out


def physical_line(k):
    """Source line k with its trigraphs replaced."""
    t = source[k]
    if index_of(t, "??") == 0:
        return t
    n = strlen(t)
    out = ""
    start = 1
    i = 1
    while i + 2 <= n:
        if code_of(char_at(t, i)) == 63 and code_of(char_at(t, i + 1)) == 63:
            r = index_of("=(/)'<!>-", char_at(t, i + 2))
            if r > 0:
                if i > start:
                    out = concat(out, substr(t, start, i - 1))
                out = concat(out, char_at("#[\\]^{|}~", r))
                i += 3
                start = i
                continue
        i += 1
    if start <= n:
        out = concat(out, substr(t, start, n))
    return out


def skip_blanks():
    global lpos
    while lpos <= llen and char_class[code_of(char_at(line, lpos)) + 1] == CL_SPACE:
        lpos += 1


def word_end(p):
    """End (exclusive) of the identifier characters starting at p in line."""
    while True:
        k = char_class[code_of(char_at(line, p)) + 1]
        if k != CL_DIGIT and k != CL_ALPHA:
            return p
        p += 1


# ---------------------------------------------------------------------------
# Preprocessor


def find_macro(name):
    if nmacro == 0:
        return 0
    key = name_key(name)
    p = index_of(macro_names, key)
    if p == 0:
        return 0
    return (p - 1) // NAME_WIDTH + 1


def directive():
    """lpos is at '#' (or '%:') at the start of a line."""
    global lpos, cond_depth, tline
    tline = ln
    if code_of(char_at(line, lpos)) == 37:
        lpos += 1
    lpos += 1
    skip_blanks()
    e = word_end(lpos)
    if e == lpos:
        lpos = llen + 1
        return 0
    name = substr(line, lpos, e - 1)
    lpos = e
    d = index_of(DIRECTIVES, concat(concat("|", name), "|"))
    skipping = 0
    if cond_depth > 0 and cond_state[cond_depth] != C_TAKING:
        skipping = 1
    if d == D_IF or d == D_IFDEF or d == D_IFNDEF:
        if cond_depth >= COND_LIMIT:
            error("#if nested too deeply")
        cond_depth += 1
        cond_else[cond_depth] = 0
        if skipping == 1:
            cond_state[cond_depth] = C_DONE
            lpos = llen + 1
            return 0
        v = 0
        if d == D_IF:
            v = pp_eval()
        else:
            v = pp_defined_name()
            if d == D_IFNDEF:
                v = 1 - v
            lpos = llen + 1
        cond_state[cond_depth] = C_WAITING
        if v == 1:
            cond_state[cond_depth] = C_TAKING
    elif d == D_ELIF or d == D_ELSE or d == D_ENDIF:
        if cond_depth == 0:
            error(concat(concat("#", name), " without #if"))
        if d == D_ENDIF:
            cond_depth -= 1
            lpos = llen + 1
            return 0
        if cond_else[cond_depth] == 1:
            error(concat(concat("#", name), " after #else"))
        st = cond_state[cond_depth]
        if d == D_ELSE:
            cond_else[cond_depth] = 1
        if st == C_TAKING:
            cond_state[cond_depth] = C_DONE
        elif st == C_WAITING:
            v = 1
            if d == D_ELIF:
                v = pp_eval()
            if v == 1:
                cond_state[cond_depth] = C_TAKING
        lpos = llen + 1
    elif skipping == 1:
        lpos = llen + 1
    elif d == D_INCLUDE:
        include_directive()
    elif d == D_DEFINE:
        define_directive()
    elif d == D_UNDEF:
        undef_directive()
    elif d == D_ERROR:
        skip_blanks()
        msg = ""
        if lpos <= llen:
            msg = substr(line, lpos, llen)
        error(concat("#error ", msg))
    elif d == D_PRAGMA:
        lazy_pragma()
        lpos = llen + 1
    elif d == D_LINE:
        line_directive()
    else:
        error(concat("unsupported preprocessing directive #", name))


def lazy_pragma():
    """#pragma __lazy FIRST LAST: the header prototypes FIRST..LAST become G_LAZY symbols."""
    global lpos
    skip_blanks()
    if index_of(line, "__lazy ") != lpos:
        return 0
    lpos += 7
    a = 0
    while char_class[code_of(char_at(line, lpos)) + 1] == CL_DIGIT:
        a = a * 10 + code_of(char_at(line, lpos)) - 48
        lpos += 1
    skip_blanks()
    b = 0
    while char_class[code_of(char_at(line, lpos)) + 1] == CL_DIGIT:
        b = b * 10 + code_of(char_at(line, lpos)) - 48
        lpos += 1
    while a <= b:
        s = find_global(proto_name[a])
        if s == 0:
            s = add_global(proto_name[a], G_LAZY, a, 0)
        a += 1
    return 0


def declare_lazy(s):
    """Read the header prototype of the G_LAZY symbol s; the token state is kept."""
    global tok, tval, tline, tstrlen, tstrtype, tunsigned, tfloat, twide, thi, at_bol, lazy_depth
    i = global_value[s]
    st = tok
    sv = tval
    sl = tline
    sn = tstrlen
    sy = tstrtype
    su = tunsigned
    sf = tfloat
    sw = twide
    sh = thi
    sb = at_bol
    push_input(proto_text[i], IN_MACRO, 0)
    lazy_depth = depth
    next_token()
    x = external_declaration()
    pop_input()
    lazy_depth = 0
    tok = st
    tval = sv
    tline = sl
    tstrlen = sn
    tstrtype = sy
    tunsigned = su
    tfloat = sf
    twide = sw
    thi = sh
    at_bol = sb


def pp_defined_name():
    """Reads a macro name, possibly in parentheses; 1 if it is defined."""
    global lpos
    skip_blanks()
    paren = 0
    if code_of(char_at(line, lpos)) == 40:
        paren = 1
        lpos += 1
        skip_blanks()
    e = word_end(lpos)
    if e == lpos:
        error("macro name missing")
    name = substr(line, lpos, e - 1)
    lpos = e
    if paren == 1:
        skip_blanks()
        if code_of(char_at(line, lpos)) != 41:
            error("missing ')' after defined")
        lpos += 1
    m = find_macro(name)
    if m > 0:
        return 1
    return 0


def pp_widen():
    """In #if, a number has type intmax_t or uintmax_t (long long here)."""
    global ev, ea, et, tsuffix_u
    w = is_wide(et)
    if w == 1:
        if tsuffix_u == 0 and ea <= INT_MAX:
            et = TY_LLONG
    elif ty_kind[et] == TK_UINT and tsuffix_u == 1:
        ea = 0
        et = TY_ULLONG
    else:
        ea = 0
        if ev < 0:
            ea = TWO32 - 1
        v = to_u(ev)
        ev = v
        et = TY_LLONG
    tsuffix_u = 0
    return 0


def pp_eval():
    """Evaluates the rest of the line as the expression of #if or #elif; returns 1 if it is not 0."""
    global pp_mode, ek, ev, ea, eb, eimm, et, top, lpos
    sk = ek
    sv = ev
    sa = ea
    sb = eb
    si = eimm
    st = et
    stop = top
    code_len = length(op)
    pp_mode = 1
    next_token()
    v = constant_expression()
    if ty_kind[et] == TK_DOUBLE:
        error("floating constant in a preprocessing expression")
    if tok != T_EOF:
        error("extra tokens in a preprocessing expression")
    pp_mode = 0
    if length(op) != code_len:
        error("preprocessing expression is not constant")
    lpos = llen + 1
    iw = is_wide(et)
    if iw == 1 and ea != 0:
        v = 1
    ek = sk
    ev = sv
    ea = sa
    eb = sb
    eimm = si
    et = st
    top = stop
    if v != 0:
        return 1
    return 0


def line_directive():
    global lpos, lshift
    skip_blanks()
    n = 0
    e = lpos
    while char_class[code_of(char_at(line, e)) + 1] == CL_DIGIT:
        n = n * 10 + code_of(char_at(line, e)) - 48
        e += 1
    if e == lpos:
        error("#line expects a line number")
    lpos = llen + 1
    if in_kind == IN_SOURCE:
        lshift = n - lno - 1


def include_header(h):
    global hline, hlast
    if hdr_done[h] == 1:
        return 0
    hdr_done[h] = 1
    if hdr_first[h] > hdr_last[h]:
        return 0
    push_input(hdr_text[hdr_first[h]], IN_HEADER, 0)
    hline = hdr_first[h]
    hlast = hdr_last[h]


def include_directive():
    global lpos
    skip_blanks()
    t = substr(line, lpos, llen)
    lpos = llen + 1
    c = code_of(char_at(t, 1))
    if c != 34 and c != 60:
        t = expand_text(t)
        t = unpainted(t)
        t = trim(t)
        c = code_of(char_at(t, 1))
    close = 62
    if c == 34:
        close = 34
    elif c != 60:
        error("expected <header> after #include")
    e = 2
    k = strlen(t)
    while e <= k and code_of(char_at(t, e)) != close:
        e += 1
    if e > k or e == 2:
        error("expected <header> after #include")
    name = substr(t, 2, e - 1)
    n = strlen(name)
    h = 0
    if n < HEADER_WIDTH - 1:
        p = index_of(HEADER_NAMES, concat(concat("|", name), substr(SPACES, 1, HEADER_WIDTH - 1 - n)))
        if p > 0:
            h = (p - 1) // HEADER_WIDTH + 1
    if h == 0:
        error(concat("no such header: ", name))
    include_header(h)


def define_directive():
    global lpos, macro_names, nmacro
    skip_blanks()
    e = word_end(lpos)
    if e == lpos or char_class[code_of(char_at(line, lpos)) + 1] != CL_ALPHA:
        error("macro name missing")
    name = substr(line, lpos, e - 1)
    lpos = e
    np = -1
    params = ""
    variadic = 0
    if code_of(char_at(line, lpos)) == 40:
        lpos += 1
        np = 0
        skip_blanks()
        if code_of(char_at(line, lpos)) == 41:
            lpos += 1
        else:
            while True:
                skip_blanks()
                e = word_end(lpos)
                if e == lpos and code_of(char_at(line, lpos)) == 46 and code_of(char_at(line, lpos + 1)) == 46:
                    if code_of(char_at(line, lpos + 2)) != 46:
                        error("expected a macro parameter name")
                    lpos += 3
                    skip_blanks()
                    if code_of(char_at(line, lpos)) != 41:
                        error("expected ')' after '...'")
                    lpos += 1
                    params = concat(params, concat("|__VA_ARGS__", substr(SPACES, 1, PARAM_WIDTH - 12)))
                    np += 1
                    variadic = 1
                    break
                if e == lpos or e - lpos > PARAM_WIDTH - 2:
                    error("expected a macro parameter name")
                pname = substr(line, lpos, e - 1)
                params = concat(params, concat(concat("|", pname), substr(SPACES, 1, PARAM_WIDTH - 1 - (e - lpos))))
                np += 1
                lpos = e
                skip_blanks()
                c = code_of(char_at(line, lpos))
                lpos += 1
                if c == 41:
                    break
                if c != 44:
                    error("expected ',' or ')' in macro parameter list")
    skip_blanks()
    body = ""
    if lpos <= llen:
        body = substr(line, lpos, llen)
    lpos = llen + 1
    m = find_macro(name)
    if m == 0:
        if nmacro >= MACRO_LIMIT:
            error("too many macros")
        key = name_key(name)
        macro_names = concat(macro_names, key)
        nmacro += 1
        m = nmacro
    if index_of(body, "%:") > 0:
        body = digraph_body(body)
    mac_body[m] = body
    mac_np[m] = np
    mac_params[m] = params
    mac_var[m] = variadic


def digraph_body(t):
    """t with %: and %:%: outside literals written as # and ##."""
    n = strlen(t)
    out = ""
    start = 1
    i = 1
    while i <= n:
        c = code_of(char_at(t, i))
        if c == 34 or c == 39:
            i += 1
            while i <= n:
                d = code_of(char_at(t, i))
                if d == c:
                    break
                if d == 92:
                    i += 1
                i += 1
            i += 1
            continue
        if c == 37 and i < n and code_of(char_at(t, i + 1)) == 58:
            if i > start:
                out = concat(out, substr(t, start, i - 1))
            out = concat(out, "#")
            i += 2
            start = i
            continue
        i += 1
    if start <= n:
        out = concat(out, substr(t, start, n))
    return out


def undef_directive():
    global lpos, macro_names
    skip_blanks()
    e = word_end(lpos)
    if e == lpos:
        error("macro name missing")
    name = substr(line, lpos, e - 1)
    lpos = llen + 1
    m = find_macro(name)
    if m == 0:
        return 0
    blank = concat("|", substr(SPACES, 1, NAME_WIDTH - 1))
    a = ""
    if m > 1:
        a = substr(macro_names, 1, (m - 1) * NAME_WIDTH)
    b = ""
    if m < nmacro:
        b = substr(macro_names, m * NAME_WIDTH + 1, strlen(macro_names))
    macro_names = concat(concat(a, blank), b)


def collect_args():
    """lpos is just after the '(' of a macro call; reads the arguments into arg_text above arg_top and returns
    their count."""
    global lpos
    n = 0
    nest = 0
    cur = ""
    start = lpos
    while True:
        if lpos > llen:
            if start <= llen:
                cur = concat(cur, substr(line, start, llen))
            cur = concat(cur, " ")
            if in_kind == IN_MACRO:
                pop_input()
                start = lpos
                continue
            more = next_line()
            if more == 0:
                error("unterminated macro call")
            start = lpos
            continue
        c = code_of(char_at(line, lpos))
        if c == 34 or c == 39:
            lpos += 1
            while lpos <= llen:
                d = code_of(char_at(line, lpos))
                if d == c:
                    break
                if d == 92:
                    lpos += 1
                lpos += 1
        elif c == 40:
            nest += 1
        elif c == 41 and nest > 0:
            nest -= 1
        elif c == 41 or (c == 44 and nest == 0):
            if lpos > start:
                cur = concat(cur, substr(line, start, lpos - 1))
            if arg_top + n >= ARG_LIMIT:
                error("too many macro arguments")
            n += 1
            arg_text[arg_top + n] = cur
            cur = ""
            start = lpos + 1
            if c == 41:
                lpos += 1
                return n
        lpos += 1


def is_blank(t):
    n = strlen(t)
    i = 1
    while i <= n:
        if char_class[code_of(char_at(t, i)) + 1] != CL_SPACE:
            return 0
        i += 1
    return 1


def trim(t):
    n = strlen(t)
    a = 1
    while a <= n and char_class[code_of(char_at(t, a)) + 1] == CL_SPACE:
        a += 1
    b = n
    while b >= a and char_class[code_of(char_at(t, b)) + 1] == CL_SPACE:
        b -= 1
    if b < a:
        return ""
    return substr(t, a, b)


def stringify(t):
    """The string literal that spells t (the # operator)."""
    u = trim(t)
    n = strlen(u)
    out = "\""
    q = 0
    i = 1
    while i <= n:
        c = code_of(char_at(u, i))
        if q == 0 and c == 96:
            i += 1
            continue
        if q == 0 and c == 47 and i < n and code_of(char_at(u, i + 1)) == 47:
            break
        if q == 0 and c == 47 and i < n and code_of(char_at(u, i + 1)) == 42:
            i += 2
            while i < n and (code_of(char_at(u, i)) != 42 or code_of(char_at(u, i + 1)) != 47):
                i += 1
            i += 2
            if code_of(char_at(out, strlen(out))) != 32:
                out = concat(out, " ")
            while i <= n and char_class[code_of(char_at(u, i)) + 1] == CL_SPACE:
                i += 1
            continue
        if q == 0 and char_class[c + 1] == CL_SPACE:
            out = concat(out, " ")
            while i <= n and char_class[code_of(char_at(u, i)) + 1] == CL_SPACE:
                i += 1
            continue
        if c == 34 or (c == 92 and q != 0):
            out = concat(out, "\\")
        out = concat(out, char_at(u, i))
        if q != 0 and c == 92 and i < n:
            i += 1
            c = code_of(char_at(u, i))
            if c == 34 or c == 92:
                out = concat(out, "\\")
            out = concat(out, char_at(u, i))
        elif q == 0 and (c == 34 or c == 39):
            q = c
        elif q != 0 and c == q:
            q = 0
        i += 1
    n = strlen(out)
    if n > 1 and code_of(char_at(out, n)) == 32:
        out = substr(out, 1, n - 1)
    return concat(out, "\"")


def paste_follows(body, j):
    """1 if '##' is the next non-blank text of body after position j."""
    n = strlen(body)
    while j <= n and char_class[code_of(char_at(body, j)) + 1] == CL_SPACE:
        j += 1
    if j < n and code_of(char_at(body, j)) == 35 and code_of(char_at(body, j + 1)) == 35:
        return 1
    return 0


def param_index(params, body, i, j):
    """Parameter number of the identifier body[i..j-1], or 0."""
    if j - i > PARAM_WIDTH - 2 or strlen(params) == 0:
        return 0
    key = concat(concat("|", substr(body, i, j - 1)), substr(SPACES, 1, PARAM_WIDTH - 1 - (j - i)))
    p = index_of(params, key)
    if p == 0:
        return 0
    return (p - 1) // PARAM_WIDTH + 1


def substitute(m, base):
    """Body of macro m with # and ## applied and its parameters replaced by arg_text[base + 1 …]: macro
    expanded, except for the operands of # and ##."""
    body = mac_body[m]
    params = mac_params[m]
    n = strlen(body)
    out = ""
    start = 1
    raw = 0
    i = 1
    while i <= n:
        c = code_of(char_at(body, i))
        if c == 34 or c == 39:
            i += 1
            while i <= n:
                d = code_of(char_at(body, i))
                if d == c:
                    break
                if d == 92:
                    i += 1
                i += 1
            i += 1
            raw = 0
            continue
        if c == 35:
            if mac_np[m] < 0 and (i == n or code_of(char_at(body, i + 1)) != 35):
                raw = 0
                i += 1
                continue
            if i > start:
                out = concat(out, substr(body, start, i - 1))
            if i < n and code_of(char_at(body, i + 1)) == 35:
                out = trim(out)
                i += 2
                while i <= n and char_class[code_of(char_at(body, i)) + 1] == CL_SPACE:
                    i += 1
                start = i
                raw = 1
                continue
            j = i + 1
            while j <= n and char_class[code_of(char_at(body, j)) + 1] == CL_SPACE:
                j += 1
            k = j
            while k <= n:
                q = char_class[code_of(char_at(body, k)) + 1]
                if q != CL_ALPHA and q != CL_DIGIT:
                    break
                k += 1
            a = param_index(params, body, j, k)
            if a == 0:
                error("'#' is not followed by a macro parameter")
            t = stringify(arg_text[base + a])
            out = concat(out, t)
            start = k
            i = k
            raw = 0
            continue
        if char_class[c + 1] != CL_ALPHA:
            if char_class[c + 1] != CL_SPACE:
                raw = 0
            i += 1
            continue
        j = i
        while j <= n:
            k = char_class[code_of(char_at(body, j)) + 1]
            if k != CL_ALPHA and k != CL_DIGIT:
                break
            j += 1
        a = param_index(params, body, i, j)
        if a > 0:
            if i > start:
                out = concat(out, substr(body, start, i - 1))
            pf = paste_follows(body, j)
            if raw == 1 or pf == 1:
                t = trim(arg_text[base + a])
                t = unpainted(t)
            else:
                t = expand_text(arg_text[base + a])
            out = concat(out, t)
            start = j
        raw = 0
        i = j
    if start <= n:
        out = concat(out, substr(body, start, n))
    return out


def expand_text(t):
    """t with all its macros expanded."""
    global arg_top
    n = strlen(t)
    out = ""
    start = 1
    i = 1
    while i <= n:
        c = code_of(char_at(t, i))
        if c == 34 or c == 39:
            i += 1
            while i <= n:
                d = code_of(char_at(t, i))
                if d == c:
                    break
                if d == 92:
                    i += 1
                i += 1
            i += 1
            continue
        k = char_class[c + 1]
        if k == CL_DIGIT:
            while i <= n:
                k = char_class[code_of(char_at(t, i)) + 1]
                if k != CL_ALPHA and k != CL_DIGIT:
                    break
                i += 1
            continue
        if k != CL_ALPHA:
            if c == 96:
                i = word_after(t, i + 1)
                continue
            i += 1
            continue
        j = word_after(t, i)
        if j - i == 8 and index_of(substr(t, i, j - 1), "__LINE__") == 1:
            if i > start:
                out = concat(out, substr(t, start, i - 1))
            out = concat(out, concat("", ln))
            start = j
            i = j
            continue
        m = find_macro(substr(t, i, j - 1))
        if m > 0 and mac_active[m] == 1:
            if i > start:
                out = concat(out, substr(t, start, i - 1))
            out = concat(out, "`")
            start = i
            i = j
            continue
        if m == 0:
            i = j
            continue
        r = ""
        e = j
        if mac_np[m] < 0:
            r = mac_body[m]
            if index_of(r, "##") > 0:
                r = substitute(m, arg_top)
        else:
            while e <= n and char_class[code_of(char_at(t, e)) + 1] == CL_SPACE:
                e += 1
            if e > n or code_of(char_at(t, e)) != 40:
                i = j
                continue
            na = text_args(t, e + 1)
            e = text_pos
            r = call_macro(m, na)
        mac_active[m] = 1
        r = expand_text(r)
        mac_active[m] = 0
        if i > start:
            out = concat(out, substr(t, start, i - 1))
        f = trailing_call(r, m, t, e)
        if f > 0:
            if f > 1:
                out = concat(out, substr(r, 1, f - 1))
            t = concat(substr(r, f, strlen(r)), substr(t, e, n))
            n = strlen(t)
            start = 1
            i = 1
            continue
        out = concat(out, r)
        start = e
        i = e
    if start <= n:
        out = concat(out, substr(t, start, n))
    return out


def unpainted(t):
    """t without the '`' marks of names that are not to be expanded again."""
    out = ""
    while True:
        p = index_of(t, "`")
        if p == 0:
            return concat(out, t)
        if p > 1:
            out = concat(out, substr(t, 1, p - 1))
        if p == strlen(t):
            return out
        t = substr(t, p + 1, strlen(t))


def word_after(t, i):
    """End (exclusive) of the identifier characters of t from i."""
    n = strlen(t)
    while i <= n:
        k = char_class[code_of(char_at(t, i)) + 1]
        if k != CL_ALPHA and k != CL_DIGIT:
            return i
        i += 1
    return i


def trailing_call(r, m, t, e):
    """If the expansion r of macro m ends in the name of another function-like macro and '(' follows at t[e], the
    position of that name in r, else 0."""
    b = strlen(r)
    while b > 0 and char_class[code_of(char_at(r, b)) + 1] == CL_SPACE:
        b -= 1
    a = b
    while a > 0:
        k = char_class[code_of(char_at(r, a)) + 1]
        if k != CL_ALPHA and k != CL_DIGIT:
            break
        a -= 1
    a += 1
    if a > b or char_class[code_of(char_at(r, a)) + 1] != CL_ALPHA:
        return 0
    if a > 1 and code_of(char_at(r, a - 1)) == 96:
        return 0
    f = find_macro(substr(r, a, b))
    if f == 0 or f == m or mac_np[f] < 0:
        return 0
    n = strlen(t)
    while e <= n and char_class[code_of(char_at(t, e)) + 1] == CL_SPACE:
        e += 1
    if e > n or code_of(char_at(t, e)) != 40:
        return 0
    return a


def text_args(t, p):
    """Arguments of a macro call in t from position p (after its '(') into arg_text above arg_top; returns their
    count and leaves the position after ')' in text_pos."""
    global text_pos
    n = strlen(t)
    count = 0
    nest = 0
    start = p
    while True:
        if p > n:
            error("unterminated macro call")
        c = code_of(char_at(t, p))
        if c == 34 or c == 39:
            p += 1
            while p <= n:
                d = code_of(char_at(t, p))
                if d == c:
                    break
                if d == 92:
                    p += 1
                p += 1
        elif c == 40:
            nest += 1
        elif c == 41 and nest > 0:
            nest -= 1
        elif c == 41 or (c == 44 and nest == 0):
            if arg_top + count >= ARG_LIMIT:
                error("too many macro arguments")
            count += 1
            arg_text[arg_top + count] = ""
            if p > start:
                arg_text[arg_top + count] = substr(t, start, p - 1)
            start = p + 1
            if c == 41:
                text_pos = p + 1
                return count
        p += 1


def expand_macro(m):
    """The identifier just read is macro m; returns 1 if it was expanded."""
    global lpos
    if mac_np[m] < 0:
        if index_of(mac_body[m], "##") > 0:
            text = substitute(m, arg_top)
            push_input(text, IN_MACRO, m)
        else:
            push_input(mac_body[m], IN_MACRO, m)
        return 1
    more = skip_space()
    if more == 0 or code_of(char_at(line, lpos)) != 40:
        return 0
    lpos += 1
    n = collect_args()
    text = call_macro(m, n)
    push_input(text, IN_MACRO, m)
    return 1


def call_macro(m, n):
    """Replacement of function-like macro m for the n arguments above arg_top."""
    global arg_top
    if mac_np[m] == 0 and n == 1:
        blank = is_blank(arg_text[arg_top + 1])
        if blank == 1:
            n = 0
    np = mac_np[m]
    if mac_var[m] == 1:
        if n == np - 1:
            n = np
            arg_text[arg_top + n] = ""
        while n > np:
            arg_text[arg_top + np] = concat(concat(arg_text[arg_top + np], ","), arg_text[arg_top + np + 1])
            i = np + 1
            while i < n:
                arg_text[arg_top + i] = arg_text[arg_top + i + 1]
                i += 1
            n -= 1
    if n != np:
        error("wrong number of macro arguments")
    base = arg_top
    arg_top += n
    text = substitute(m, base)
    arg_top = base
    return text


def blank_run(p):
    """p moved past at most four blanks of line, without a loop so that it stays in one state."""
    if p <= llen and char_class[code_of(char_at(line, p)) + 1] == CL_SPACE:
        p += 1
        if p <= llen and char_class[code_of(char_at(line, p)) + 1] == CL_SPACE:
            p += 1
            if p <= llen and char_class[code_of(char_at(line, p)) + 1] == CL_SPACE:
                p += 1
                if p <= llen and char_class[code_of(char_at(line, p)) + 1] == CL_SPACE:
                    p += 1
    return p


def skip_space():
    """Skip blanks, comments and preprocessing directives; returns 0 at end of input."""
    global lpos
    while True:
        lpos = blank_run(lpos)
        if lpos > llen:
            if pp_mode == 1 and in_kind != IN_MACRO:
                return 0
            if lazy_depth > 0 and depth == lazy_depth:
                return 0
            if pp_mode == 1:
                pop_input()
                continue
            more = next_line()
            if more == 0:
                return 0
            continue
        c = code_of(char_at(line, lpos))
        if char_class[c + 1] == CL_SPACE:
            lpos += 1
            continue
        if pp_mode == 0 and cond_depth > 0 and in_kind != IN_MACRO and cond_state[cond_depth] != C_TAKING:
            if at_bol == 1 and (c == 35 or (c == 37 and code_of(char_at(line, lpos + 1)) == 58)):
                directive()
            else:
                lpos = llen + 1
            continue
        if at_bol == 1 and in_kind != IN_MACRO and (c == 35 or (c == 37 and code_of(char_at(line, lpos + 1)) == 58)):
            directive()
            continue
        if c == 47:
            d = code_of(char_at(line, lpos + 1))
            if d == 47:
                lpos = llen + 1
                continue
            if d == 42:
                lpos += 2
                while True:
                    if lpos >= llen:
                        more = next_line()
                        if more == 0:
                            error("unterminated comment")
                        continue
                    if code_of(char_at(line, lpos)) == 42 and code_of(char_at(line, lpos + 1)) == 47:
                        lpos += 2
                        break
                    lpos += 1
                continue
        return 1


def lex_escape():
    """lpos is just after a backslash; returns the character code and advances."""
    global lpos, esc_ucn
    esc_ucn = 0
    c = code_of(char_at(line, lpos))
    lpos += 1
    if c == 110:
        return 10
    if c == 116:
        return 9
    if c == 114:
        return 13
    if c == 97:
        return 7
    if c == 98:
        return 8
    if c == 102:
        return 12
    if c == 118:
        return 11
    if c == 120:
        v = 0
        n = 0
        while True:
            d = code_of(char_at(line, lpos))
            if char_class[d + 1] == CL_DIGIT:
                v = v * 16 + d - 48
            elif d >= 97 and d <= 102:
                v = v * 16 + d - 87
            elif d >= 65 and d <= 70:
                v = v * 16 + d - 55
            else:
                break
            lpos += 1
            n += 1
        if n == 0:
            error("\\x used with no following hex digits")
        return v
    if c >= 48 and c <= 55:
        v = c - 48
        n = 1
        while n < 3:
            d = code_of(char_at(line, lpos))
            if d < 48 or d > 55:
                break
            v = v * 8 + d - 48
            lpos += 1
            n += 1
        return v
    if c == 92 or c == 39 or c == 34 or c == 63:
        return c
    if c == 117 or c == 85:
        esc_ucn = 1
        k = 4
        if c == 85:
            k = 8
        v = 0
        while k > 0:
            d = code_of(char_at(line, lpos))
            if char_class[d + 1] == CL_DIGIT:
                v = v * 16 + d - 48
            elif d >= 97 and d <= 102:
                v = v * 16 + d - 87
            elif d >= 65 and d <= 70:
                v = v * 16 + d - 55
            else:
                error("incomplete universal character name")
            lpos += 1
            k -= 1
        return v
    error("unknown escape sequence")


def float_end(p):
    """End (exclusive) of the floating constant starting at p in line, or 0 if it is an integer constant."""
    q = p
    while char_class[code_of(char_at(line, q)) + 1] == CL_DIGIT:
        q += 1
    c = code_of(char_at(line, q))
    if c != 46 and c != 101 and c != 69:
        return 0
    if c == 46:
        q += 1
        while char_class[code_of(char_at(line, q)) + 1] == CL_DIGIT:
            q += 1
        c = code_of(char_at(line, q))
    if c == 101 or c == 69:
        e = q + 1
        d = code_of(char_at(line, e))
        if d == 43 or d == 45:
            e += 1
        if char_class[code_of(char_at(line, e)) + 1] != CL_DIGIT:
            error("exponent has no digits")
        q = e
        while char_class[code_of(char_at(line, q)) + 1] == CL_DIGIT:
            q += 1
    return q


def lex_float(e):
    global lpos, tok, tval, tunsigned, tfloat
    text = substr(line, lpos, e - 1)
    if code_of(char_at(text, 1)) == 46:
        text = concat("0", text)
    lpos = e
    c = code_of(char_at(line, lpos))
    tfloat = 1
    if c == 102 or c == 70:
        tfloat = 2
        lpos += 1
    elif c == 108 or c == 76:
        tfloat = 3
        lpos += 1
    tok = T_NUM
    tval = parse_float(text)
    tunsigned = 0


def hex_value(c):
    if c >= 48 and c <= 57:
        return c - 48
    if c >= 97 and c <= 102:
        return c - 87
    if c >= 65 and c <= 70:
        return c - 55
    return -1


def hex_float():
    """lpos is at 0x; lexes a hexadecimal floating constant and returns 1, or returns 0 for an integer."""
    global lpos, tok, tval, tunsigned, tfloat, twide
    q = lpos + 2
    while True:
        h = hex_value(code_of(char_at(line, q)))
        if h < 0:
            break
        q += 1
    c = code_of(char_at(line, q))
    if c != 46 and c != 112 and c != 80:
        return 0
    m = 0
    e = 0
    q = lpos + 2
    while True:
        h = hex_value(code_of(char_at(line, q)))
        if h < 0:
            break
        m = fmul(m, 16)
        m = fadd(m, h)
        q += 1
    if code_of(char_at(line, q)) == 46:
        q += 1
        while True:
            h = hex_value(code_of(char_at(line, q)))
            if h < 0:
                break
            m = fmul(m, 16)
            m = fadd(m, h)
            e -= 4
            q += 1
    c = code_of(char_at(line, q))
    if c != 112 and c != 80:
        error("hexadecimal floating constant requires an exponent")
    q += 1
    sign = 1
    c = code_of(char_at(line, q))
    if c == 43 or c == 45:
        if c == 45:
            sign = -1
        q += 1
    if char_class[code_of(char_at(line, q)) + 1] != CL_DIGIT:
        error("exponent has no digits")
    x = 0
    while char_class[code_of(char_at(line, q)) + 1] == CL_DIGIT:
        x = x * 10 + code_of(char_at(line, q)) - 48
        q += 1
    e += sign * x
    while e > 0 and m != 0:
        m = fmul(m, 2)
        e -= 1
    while e < 0 and m != 0:
        fdiv_to(m, 2)
        m = fres[1]
        e += 1
    c = code_of(char_at(line, q))
    tfloat = 1
    if c == 102 or c == 70:
        tfloat = 2
        q += 1
    elif c == 108 or c == 76:
        tfloat = 3
        q += 1
    lpos = q
    tok = T_NUM
    tval = m
    tunsigned = 0
    twide = 0
    return 1


def add_digit(base, d):
    global nlo, nhi
    v = nlo * base + d
    nlo = v % TWO32
    nhi = nhi * base + v // TWO32
    if nhi >= TWO32:
        error("integer constant is too large")


def lex_number():
    global lpos, tok, tval, tunsigned, tfloat, twide, thi, nlo, nhi, tsuffix_u
    base = 10
    tfloat = 0
    nlo = 0
    nhi = 0
    c = code_of(char_at(line, lpos))
    d = code_of(char_at(line, lpos + 1))
    if c != 48 or (d != 120 and d != 88):
        e = float_end(lpos)
        if e > 0:
            lex_float(e)
            twide = 0
            return 0
    if c == 48 and (d == 120 or d == 88):
        hf = hex_float()
        if hf == 1:
            return 0
        base = 16
        lpos += 2
        while True:
            c = code_of(char_at(line, lpos))
            if char_class[c + 1] == CL_DIGIT:
                add_digit(16, c - 48)
            elif c >= 97 and c <= 102:
                add_digit(16, c - 87)
            elif c >= 65 and c <= 70:
                add_digit(16, c - 55)
            else:
                break
            lpos += 1
    elif c == 48:
        base = 8
        while char_class[code_of(char_at(line, lpos)) + 1] == CL_DIGIT:
            add_digit(8, code_of(char_at(line, lpos)) - 48)
            lpos += 1
    else:
        while char_class[code_of(char_at(line, lpos)) + 1] == CL_DIGIT:
            add_digit(10, code_of(char_at(line, lpos)) - 48)
            lpos += 1
    u = 0
    nl = 0
    while True:
        c = code_of(char_at(line, lpos))
        if c == 117 or c == 85:
            u = 1
        elif c == 108 or c == 76:
            nl += 1
        else:
            break
        lpos += 1
    w = 0
    if nl >= 2:
        w = 1
    tsuffix_u = u
    if nhi > 0 or nlo > INT_MAX:
        if u == 0 and base != 10 and nhi == 0:
            u = 1
        elif u == 0 and base == 10 and nhi == 0:
            w = 1
        elif nhi > 0:
            w = 1
    if w == 1 and u == 0 and nhi > INT_MAX:
        if base == 10:
            error("integer constant is too large for long long")
        u = 1
    tok = T_NUM
    tval = nlo
    thi = nhi
    tunsigned = u
    if nl == 1 and w == 0:
        tunsigned = u + 2
    twide = w


def keyword_token(name):
    """Keyword token for name, or T_ID."""
    n = strlen(name)
    if n > KW_WIDTH - 2:
        return T_ID
    p = index_of(KEYWORDS, concat(concat("|", name), substr(SPACES, 1, KW_WIDTH - 1 - n)))
    if p == 0:
        return T_ID
    return KW_BASE + (p - 1) // KW_WIDTH


def lex_word():
    """Returns 1 if the word was a macro that is now expanded."""
    global lpos, tok, tval, tunsigned, twide
    start = lpos
    lpos = word_end(lpos)
    n = lpos - start
    q = code_of(char_at(line, lpos))
    if n <= 2 and (q == 34 or q == 39):
        c1 = code_of(char_at(line, start))
        enc = 0
        if n == 1 and c1 == 76:
            enc = 1
        elif n == 1 and c1 == 117:
            enc = 2
        elif n == 1 and c1 == 85:
            enc = 3
        elif n == 2 and c1 == 117 and code_of(char_at(line, start + 1)) == 56:
            enc = 4
        if enc > 0:
            if q == 34:
                lex_string(enc)
                return 0
            if enc != 4:
                char_constant(enc)
                return 0
    name = substr(line, start, lpos - 1)
    if nmacro > 0 and lazy_depth == 0 and painted == 0:
        m = find_macro(name)
        if m > 0 and mac_active[m] == 0:
            expanded = expand_macro(m)
            if expanded == 1:
                return 1
    n = lpos - start
    if pp_mode == 1:
        tok = T_NUM
        tval = 0
        tunsigned = 0
        twide = 0
        if n == 7 and index_of(name, "defined") == 1:
            tval = pp_defined_name()
        return 0
    if n == 8 and index_of(name, "__LINE__") == 1:
        tok = T_NUM
        tval = ln
        tunsigned = 0
        twide = 0
        return 0
    if n == 8 and index_of(name, "__FILE__") == 1:
        string_token(FILE_NAME)
        return 0
    if n == 8 and index_of(name, "__DATE__") == 1:
        t = date_text()
        string_token(t)
        return 0
    if n == 8 and index_of(name, "__TIME__") == 1:
        t = time_text()
        string_token(t)
        return 0
    if n == 8 and index_of(name, "__func__") == 1 and in_func == 1:
        string_token(cur_func)
        return 0
    if n == 7 and index_of(name, "_Pragma") == 1:
        pragma_operator()
        return 1
    tval = name
    if n == 13 and index_of(name, "_Thread_local") == 1:
        tok = T_THREAD_LOCAL
        return 0
    tok = keyword_token(name)
    if tok == T_ID and n == 17:
        if index_of(name, "__builtin_va_list") == 1:
            tok = T_VA_LIST
    return 0


MONTHS = "JanFebMarAprMayJunJulAugSepOctNovDec"


def two_digits(v, pad):
    if v < 10:
        return concat(pad, v)
    return concat("", v)


def date_text():
    m = date_month()
    d = date_day()
    t = two_digits(d, " ")
    y = date_year()
    return concat(concat(concat(substr(MONTHS, m * 3 - 2, m * 3), " "), t), concat(" ", y))


def time_text():
    h = date_hour()
    a = two_digits(h, "0")
    mi = date_minute()
    b = two_digits(mi, "0")
    se = date_second()
    c = two_digits(se, "0")
    return concat(concat(concat(a, ":"), concat(b, ":")), c)


def pragma_operator():
    """_Pragma ( string-literal ): skipped."""
    global lpos
    more = skip_space()
    if more == 0 or code_of(char_at(line, lpos)) != 40:
        error("expected '(' after _Pragma")
    lpos += 1
    more = skip_space()
    if more == 0 or code_of(char_at(line, lpos)) != 34:
        error("_Pragma takes a string literal")
    lpos += 1
    while lpos <= llen and code_of(char_at(line, lpos)) != 34:
        if code_of(char_at(line, lpos)) == 92:
            lpos += 1
        lpos += 1
    lpos += 1
    more = skip_space()
    if more == 0 or code_of(char_at(line, lpos)) != 41:
        error("expected ')' after _Pragma")
    lpos += 1


def string_token(text):
    """A string literal token with the characters of text."""
    global tok, tval, tstrlen, tstrtype, data_end
    n = strlen(text)
    start = data_end + 1
    if data_end + n + 1 > LIST_LIMIT:
        error("string literals do not fit in memory")
    i = 1
    while i <= n:
        data_end += 1
        mem[data_end] = code_of(char_at(text, i))
        i += 1
    data_end += 1
    mem[data_end] = 0
    tok = T_STR
    tval = start
    tstrlen = n + 1
    tstrtype = TY_CHAR


def lex_string(enc):
    """String literal (lpos at '"'): stores its code units and a terminating 0 in mem. enc: 0 plain, 1 L, 2 u,
    3 U, 4 u8."""
    global lpos, tok, tval, tstrlen, tstrtype, data_end
    lpos += 1
    start = data_end + 1
    while True:
        if lpos > llen:
            error("missing terminating \" character")
        if data_end + 5 > LIST_LIMIT:
            error("string literals do not fit in memory")
        c = code_of(char_at(line, lpos))
        lpos += 1
        if c == 34:
            break
        u = 1
        if c == 92:
            c = lex_escape()
            u = esc_ucn
        if enc == 4 and u == 1 and c > 127:
            put_utf8(c)
        elif enc == 2 and c > 65535:
            data_end += 1
            mem[data_end] = 55296 + (c - 65536) // 1024
            data_end += 1
            mem[data_end] = 56320 + (c - 65536) % 1024
        else:
            data_end += 1
            mem[data_end] = c
    data_end += 1
    mem[data_end] = 0
    tok = T_STR
    tval = start
    tstrlen = data_end - start + 1
    tstrtype = TY_CHAR
    if enc == 1:
        tstrtype = TY_LONG
    elif enc == 2:
        tstrtype = TY_USHORT
    elif enc == 3:
        tstrtype = TY_UINT


def put_utf8(c):
    global data_end
    if c < 2048:
        data_end += 1
        mem[data_end] = 192 + c // 64
    else:
        if c < 65536:
            data_end += 1
            mem[data_end] = 224 + c // 4096
        else:
            data_end += 1
            mem[data_end] = 240 + c // 262144
            data_end += 1
            mem[data_end] = 128 + c // 4096 % 64
        data_end += 1
        mem[data_end] = 128 + c // 64 % 64
    data_end += 1
    mem[data_end] = 128 + c % 64


def char_constant(enc):
    """Character constant (lpos at "'"); enc as in lex_string."""
    global lpos, tok, tval, tunsigned, tfloat, twide
    lpos += 1
    c = code_of(char_at(line, lpos))
    lpos += 1
    if c == 92:
        c = lex_escape()
    while enc == 0 and code_of(char_at(line, lpos)) != 39 and lpos <= llen:
        d = code_of(char_at(line, lpos))
        lpos += 1
        if d == 92:
            d = lex_escape()
        c = (c % 16777216) * 256 + d % 256
    if code_of(char_at(line, lpos)) != 39:
        error("missing terminating ' character")
    lpos += 1
    if c > INT_MAX:
        c = c - TWO32
    if enc == 2 and c > 65535:
        error("character constant too large for its type")
    tok = T_NUM
    tval = c
    tunsigned = 0
    if enc == 1:
        tunsigned = 2
    elif enc == 2:
        tunsigned = 4
    elif enc == 3:
        tunsigned = 1
    tfloat = 0
    twide = 0


def lex_operator(c):
    """Operator or punctuation starting with code c at lpos."""
    global lpos, tok
    d = code_of(char_at(line, lpos + 1))
    e = code_of(char_at(line, lpos + 2))
    tok = c
    n = 1
    if c == 43:
        if d == 43:
            tok = T_INC
            n = 2
        elif d == 61:
            tok = T_ADDA
            n = 2
    elif c == 45:
        if d == 45:
            tok = T_DEC
            n = 2
        elif d == 61:
            tok = T_SUBA
            n = 2
        elif d == 62:
            tok = T_ARROW
            n = 2
    elif c == 42 and d == 61:
        tok = T_MULA
        n = 2
    elif c == 47 and d == 61:
        tok = T_DIVA
        n = 2
    elif c == 37 and d == 61:
        tok = T_MODA
        n = 2
    elif c == 37 and d == 62:
        tok = 125
        n = 2
    elif c == 60 and d == 58:
        tok = 91
        n = 2
    elif c == 60 and d == 37:
        tok = 123
        n = 2
    elif c == 58 and d == 62:
        tok = 93
        n = 2
    elif c == 61 and d == 61:
        tok = T_EQ
        n = 2
    elif c == 33 and d == 61:
        tok = T_NE
        n = 2
    elif c == 60:
        if d == 60:
            tok = T_SHL
            n = 2
            if e == 61:
                tok = T_SHLA
                n = 3
        elif d == 61:
            tok = T_LE
            n = 2
    elif c == 62:
        if d == 62:
            tok = T_SHR
            n = 2
            if e == 61:
                tok = T_SHRA
                n = 3
        elif d == 61:
            tok = T_GE
            n = 2
    elif c == 38:
        if d == 38:
            tok = T_ANDAND
            n = 2
        elif d == 61:
            tok = T_ANDA
            n = 2
    elif c == 124:
        if d == 124:
            tok = T_OROR
            n = 2
        elif d == 61:
            tok = T_ORA
            n = 2
    elif c == 94 and d == 61:
        tok = T_XORA
        n = 2
    elif c == 46 and d == 46 and e == 46:
        tok = T_ELLIPSIS
        n = 3
    lpos += n


def next_token():
    global tok, tval, tline, lpos, at_bol, tunsigned, tfloat, twide, painted
    more = skip_space()
    tline = ln
    if more == 0:
        tok = T_EOF
        return 0
    at_bol = 0
    c = code_of(char_at(line, lpos))
    k = char_class[c + 1]
    if k == CL_DIGIT or (c == 46 and char_class[code_of(char_at(line, lpos + 1)) + 1] == CL_DIGIT):
        lex_number()
        return 0
    if k == CL_ALPHA:
        expanded = lex_word()
        if expanded == 1:
            next_token()
        return 0
    if c == 34:
        lex_string(0)
        return 0
    if c == 39:
        char_constant(0)
        return 0
    if c == 96 and char_class[code_of(char_at(line, lpos + 1)) + 1] == CL_ALPHA:
        lpos += 1
        painted = 1
        expanded = lex_word()
        painted = 0
        return 0
    if c == 0 or c == 127:
        error("stray character in program")
    lex_operator(c)
    return 0


def expect(t, what):
    if tok != t:
        error(concat("expected ", what))
    next_token()


def paren_starts_declarator():
    """tok is '(' in declarator position: 1 if a nested declarator follows, 0 if a parameter list."""
    p = lpos
    while char_class[code_of(char_at(line, p)) + 1] == CL_SPACE and p <= llen:
        p += 1
    c = code_of(char_at(line, p))
    if c == 42 or c == 40 or c == 91:
        return 1
    if char_class[c + 1] != CL_ALPHA:
        return 0
    q = p
    while char_class[code_of(char_at(line, q)) + 1] == CL_ALPHA or char_class[code_of(char_at(line, q)) + 1] == CL_DIGIT:
        q += 1
    name = substr(line, p, q - 1)
    t = keyword_token(name)
    if is_spec[t + 1] == 1:
        return 0
    m = find_macro(name)
    if m > 0 and mac_np[m] >= 0:
        while char_class[code_of(char_at(line, q)) + 1] == CL_SPACE and q <= llen:
            q += 1
        if code_of(char_at(line, q)) != 40:
            m = 0
    if m > 0 or (q - p == 17 and index_of(name, "__builtin_va_list") == 1):
        return 0
    tt = typedef_type(name)
    if tt > 0:
        return 0
    return 1


# ---------------------------------------------------------------------------
# Symbols


def name_key(name):
    n = strlen(name)
    if n > 63:
        name = substr(name, 1, 63)
        n = 63
    return concat(concat("|", name), substr(SPACES, 1, 64 - n))


def find_local(name):
    key = name_key(name)
    p = index_of(local_names, key)
    if p == 0:
        return 0
    return nlocal - (p - 1) // NAME_WIDTH


def add_local(name, reg, t):
    global local_names, nlocal
    key = name_key(name)
    local_names = concat(key, local_names)
    nlocal += 1
    local_reg[nlocal] = reg
    local_type[nlocal] = t
    local_kind[nlocal] = L_VAR
    local_regq[nlocal] = 0


def drop_locals(count):
    """Forget the newest locals until only `count` remain."""
    global local_names, nlocal
    if count == 0:
        local_names = ""
    elif count < nlocal:
        local_names = substr(local_names, (nlocal - count) * NAME_WIDTH + 1, strlen(local_names))
    nlocal = count


def find_global(name):
    key = name_key(name)
    p = index_of(global_names, key)
    if p == 0:
        return 0
    return (p - 1) // NAME_WIDTH + 1


def add_global(name, kind, value, t):
    global global_names, nglobal
    key = name_key(name)
    global_names = concat(global_names, key)
    nglobal += 1
    global_kind[nglobal] = kind
    global_value[nglobal] = value
    global_type[nglobal] = t
    global_init[nglobal] = 0
    return nglobal


def typedef_type(name):
    """The type named by typedef name, or 0."""
    s = find_local(name)
    if s > 0:
        if local_kind[s] == L_TYPEDEF:
            return local_type[s]
        return 0
    s = find_global(name)
    if s > 0 and global_kind[s] == G_TYPEDEF:
        return global_type[s]
    return 0


def starts_decl():
    """1 if tok starts declaration specifiers."""
    if is_spec[tok + 1] == 1:
        return 1
    if tok != T_ID:
        return 0
    t = typedef_type(tval)
    if t > 0:
        return 1
    return 0


def define_constant(name, v):
    if in_func == 1:
        add_local(name, v, TY_INT)
        local_kind[nlocal] = L_CONST
        return 0
    s = find_global(name)
    if s != 0:
        error(concat("redefinition of ", name))
    s = add_global(name, G_CONST, v, TY_INT)


def same_type(a, b):
    while True:
        if a == b:
            return 1
        if ty_kind[a] != ty_kind[b] or ty_qual[a] != ty_qual[b]:
            return 0
        a = unq(a)
        b = unq(b)
        if a == b:
            return 1
        k = ty_kind[a]
        if k == TK_ARRAY:
            if ty_len[a] >= 0 and ty_len[b] >= 0 and ty_len[a] != ty_len[b]:
                return 0
        elif k == TK_FUNC:
            pa = ty_params[a]
            pb = ty_params[b]
            if pa > 0 and pb > 0:
                if ty_len[a] != ty_len[b]:
                    return 0
                n = ty_len[a]
                if n >= VARIADIC:
                    n -= VARIADIC
                i = 0
                while i < n:
                    same = same_type(fparam[pa + i], fparam[pb + i])
                    if same == 0:
                        return 0
                    i += 1
        elif k != TK_PTR:
            return 0
        a = ty_base[a]
        b = ty_base[b]


def global_name(s):
    key = substr(global_names, (s - 1) * NAME_WIDTH + 2, s * NAME_WIDTH)
    p = index_of(key, " ")
    if p == 0:
        return key
    return substr(key, 1, p - 1)


# ---------------------------------------------------------------------------
# Types


def new_type(kind, base, n, size):
    global nty
    nty += 1
    ty_kind[nty] = kind
    ty_base[nty] = base
    ty_len[nty] = n
    ty_size[nty] = size
    ty_qual[nty] = 0
    ty_unq[nty] = 0
    ty_qlist[nty] = 0
    ty_qnext[nty] = 0
    return nty


def pointer_to(t):
    if ty_ptr[t] != 0:
        return ty_ptr[t]
    p = new_type(TK_PTR, t, 0, 1)
    ty_ptr[t] = p
    return p


def unq(t):
    """t without its qualifiers."""
    u = ty_unq[t]
    if u == 0:
        return t
    return u


def qual_or(a, b):
    """Union of the qualifier sets a and b."""
    r = 0
    m = 1
    while m <= 4:
        if a // m % 2 == 1 or b // m % 2 == 1:
            r += m
        m = m * 2
    return r


def quals_cover(a, b):
    """1 if the qualifier set a has every qualifier of b."""
    m = 1
    while m <= 4:
        if b // m % 2 == 1 and a // m % 2 == 0:
            return 0
        m = m * 2
    return 1


def qualified(t, q):
    """t with the qualifiers q added; qualifying an array qualifies its elements."""
    if q == 0:
        return t
    u = unq(t)
    q = qual_or(q, ty_qual[t])
    k = ty_kind[u]
    if k == TK_ARRAY:
        e = qualified(ty_base[u], q)
        a = array_of(e, ty_len[u])
        return a
    if k == TK_FUNC:
        return u
    v = ty_qlist[u]
    while v != 0:
        if ty_qual[v] == q:
            return v
        v = ty_qnext[v]
    v = new_type(k, ty_base[u], ty_len[u], ty_size[u])
    ty_params[v] = ty_params[u]
    ty_mfirst[v] = ty_mfirst[u]
    ty_mnames[v] = ty_mnames[u]
    ty_unq[v] = u
    ty_qual[v] = q
    ty_qnext[v] = ty_qlist[u]
    ty_qlist[u] = v
    return v


def is_const(t):
    """1 if an lvalue of type t can't be modified: t is const, or a struct or union with a const member."""
    if ty_qual[t] % 2 == 1:
        return 1
    ir = is_record(t)
    if ir == 0 or ty_len[t] < 0:
        return 0
    m = ty_mfirst[t]
    last = m + ty_len[t]
    while m < last:
        c = is_const(memb_type[m])
        if c == 1:
            return 1
        m += 1
    return 0


def array_of(t, n):
    k = ty_kind[t]
    if k == TK_VOID or k == TK_FUNC:
        error("array of void or of functions")
    if (k == TK_ARRAY or k == TK_STRUCT or k == TK_UNION) and ty_len[t] < 0:
        error("array has incomplete element type")
    size = 0
    if n > 0:
        size = n * ty_size[t]
    a = new_type(TK_ARRAY, t, n, size)
    return a


def function_returning(t, n):
    k = ty_kind[t]
    if k == TK_ARRAY or k == TK_FUNC:
        error("function cannot return an array or a function")
    f = new_type(TK_FUNC, t, n, 0)
    return f


def set_array_length(t, n):
    ty_len[t] = n
    ty_size[t] = n * ty_size[ty_base[t]]


def is_scalar(t):
    k = ty_kind[t]
    if k == TK_INT or k == TK_CHAR or k == TK_UINT or k == TK_BOOL or k == TK_DOUBLE or k == TK_PTR:
        return 1
    if k == TK_LLONG or k == TK_ULLONG:
        return 1
    return 0


def is_arith(t):
    k = ty_kind[t]
    if k == TK_INT or k == TK_CHAR or k == TK_UINT or k == TK_BOOL or k == TK_DOUBLE:
        return 1
    if k == TK_LLONG or k == TK_ULLONG:
        return 1
    return 0


def is_integer(t):
    k = ty_kind[t]
    if k == TK_INT or k == TK_CHAR or k == TK_UINT or k == TK_BOOL:
        return 1
    return 0


def is_record(t):
    k = ty_kind[t]
    if k == TK_STRUCT or k == TK_UNION:
        return 1
    return 0


def is_complete(t):
    """0 for void, an array of unknown length and a struct or union that is only declared."""
    k = ty_kind[t]
    if k == TK_VOID or k == TK_FUNC:
        return 0
    if k == TK_ARRAY or k == TK_STRUCT or k == TK_UNION:
        if ty_len[t] < 0:
            return 0
    return 1


def to_u(v):
    return v % TWO32


def to_s(v):
    return (v + 2147483648) % TWO32 - 2147483648


# ---------------------------------------------------------------------------
# Declarations: specifiers and declarators


def specifiers():
    """Declaration specifiers; returns the (qualified) base type and leaves the storage class in storage and the
    function specifiers (inline, _Noreturn) in func_spec."""
    b = base_specifiers()
    if spec_cv != 0:
        b = qualified(b, spec_cv)
    return b


def base_specifiers():
    global storage, func_spec, reg_spec, spec_cv
    base = 0
    nbase = 0
    nlong = 0
    nshort = 0
    sig = 0
    any_spec = 0
    uns = 0
    restr = 0
    cv = 0
    storage = S_NONE
    func_spec = 0
    reg_spec = 0
    while True:
        t = tok
        if t == K_INT:
            if base == 0:
                base = TY_INT
            nbase += 1
        elif t == K_CHAR:
            base = TY_CHAR
            nbase += 1
        elif t == K_VOID:
            base = TY_VOID
            nbase += 1
        elif t == T_VA_LIST:
            base = pointer_to(TY_INT)
            nbase += 1
        elif t == K_LONG:
            nlong += 1
        elif t == K_SHORT:
            nshort += 1
        elif t == K_SIGNED:
            sig = 1
        elif t == K_UNSIGNED:
            uns = 1
        elif t == K_REGISTER:
            reg_spec = 1
        elif t == K_CONST:
            cv = qual_or(cv, 1)
        elif t == K_VOLATILE:
            cv = qual_or(cv, 2)
        elif t == K_AUTO or t == T_THREAD_LOCAL:
            pass
        elif t == K_INLINE or t == K_NORETURN:
            func_spec = 1
        elif t == K_RESTRICT:
            restr = 1
        elif t == K_BOOL:
            base = TY_BOOL
            nbase += 1
        elif t == K_FLOAT:
            base = TY_FLOAT
            nbase += 1
        elif t == K_DOUBLE:
            base = TY_DOUBLE
            nbase += 1
        elif t == K_ALIGNAS:
            skip_parens()
            any_spec = 1
            continue
        elif t == K_TYPEDEF or t == K_STATIC or t == K_EXTERN:
            if storage != S_NONE:
                error("multiple storage classes in declaration specifiers")
            storage = S_TYPEDEF
            if t == K_STATIC:
                storage = S_STATIC
            elif t == K_EXTERN:
                storage = S_EXTERN
        elif t == K_ENUM:
            enum_specifier()
            base = TY_ENUM
            nbase += 1
            any_spec = 1
            continue
        elif t == K_STRUCT or t == K_UNION:
            base = struct_specifier(t)
            nbase += 1
            any_spec = 1
            continue
        elif t == T_ID and nbase == 0 and nlong == 0 and nshort == 0 and sig == 0 and uns == 0:
            tt = typedef_type(tval)
            if tt == 0:
                break
            base = tt
            nbase += 1
        elif is_spec[t + 1] == 1:
            error(concat(tval, " is not supported yet"))
        else:
            break
        any_spec = 1
        next_token()
    if nbase > 1:
        error("two or more data types in declaration specifiers")
    if nlong > 2 or nshort > 1:
        error("duplicate type specifier")
    if (sig == 1 and uns == 1) or (nlong > 0 and nshort > 0):
        error("invalid combination of type specifiers")
    if base == 0:
        if any_spec == 0:
            error("expected a type")
        if nlong == 0 and nshort == 0 and sig == 0 and uns == 0:
            error("type specifier missing in declaration")
        base = TY_INT
    if base == TY_ENUM:
        base = TY_INT
        if nlong > 0 or nshort > 0 or sig == 1 or uns == 1:
            error("invalid combination of type specifiers")
        nbase = 2
    if restr == 1 and ty_kind[base] != TK_PTR:
        error("invalid use of restrict")
    if restr == 1:
        cv = qual_or(cv, 4)
    spec_cv = cv
    if base == TY_CHAR:
        if nlong > 0 or nshort > 0:
            error("invalid combination of type specifiers")
        if uns == 1:
            return TY_UCHAR
        if sig == 1:
            return TY_SCHAR
        return TY_CHAR
    if base == TY_DOUBLE and nlong == 1 and nshort == 0 and sig == 0 and uns == 0:
        return TY_LDOUBLE
    if base != TY_INT or nbase == 2:
        if nlong > 0 or nshort > 0 or sig == 1 or uns == 1:
            error("invalid combination of type specifiers")
        return base
    if nlong == 2:
        base = TY_LLONG
        if uns == 1:
            base = TY_ULLONG
    elif nlong == 1:
        base = TY_LONG
        if uns == 1:
            base = TY_ULONG
    elif nshort == 1:
        base = TY_SHORT
        if uns == 1:
            base = TY_USHORT
    elif uns == 1:
        base = TY_UINT
    return base


def is_wide(t):
    k = ty_kind[t]
    if k == TK_LLONG or k == TK_ULLONG:
        return 1
    return 0


def is_multi(t):
    """1 for the types whose values take more than one word: struct, union, long long."""
    k = ty_kind[t]
    if k == TK_STRUCT or k == TK_UNION or k == TK_LLONG or k == TK_ULLONG:
        return 1
    return 0


def find_tag(name):
    tn = concat("#", name)
    s = find_local(tn)
    if s > 0:
        return local_type[s]
    s = find_global(tn)
    if s > 0:
        return global_type[s]
    return 0


def declare_tag(name, t):
    tn = concat("#", name)
    if in_func == 1:
        add_local(tn, 0, t)
        local_kind[nlocal] = L_TAG
        return 0
    s = add_global(tn, G_TAG, 0, t)


def struct_specifier(kw):
    """tok is struct or union; returns the type."""
    global storage
    kind = TK_STRUCT
    if kw == K_UNION:
        kind = TK_UNION
    next_token()
    name = ""
    if tok == T_ID:
        name = tval
        next_token()
    t = 0
    if strlen(name) > 0:
        t = find_tag(name)
        if t > 0 and ty_kind[t] != kind:
            error(concat("wrong kind of tag: ", name))
    if tok != 123:
        if strlen(name) == 0:
            error("expected a struct or union name")
        if t == 0:
            t = new_type(kind, 0, -1, 0)
            declare_tag(name, t)
        return t
    if t > 0 and ty_len[t] >= 0:
        t = 0
    if t == 0:
        t = new_type(kind, 0, -1, 0)
        if strlen(name) > 0:
            declare_tag(name, t)
    saved = storage
    record_body(t)
    storage = saved
    return t


def record_body(t):
    """tok is '{' of the member list of struct or union t."""
    global nms, nmemb, nanon
    next_token()
    first = nms
    size = 0
    names = ""
    unit = -1
    unit_off = 0
    flex = 0
    while tok != 125:
        if tok == T_ID:
            sa = same_word(tval, "_Static_assert")
            if sa == 1:
                static_assert()
                continue
        sd = starts_decl()
        if sd == 0:
            error("expected a member declaration")
        b = specifiers()
        if storage != S_NONE or func_spec == 1:
            error("storage class or function specifier in a member declaration")
        rb = is_record(b)
        if tok == 59 and rb == 1:
            nanon += 1
            key = name_key(concat("#", nanon))
            names = concat(names, key)
            nms += 1
            ms_type[nms] = b
            ms_bits[nms] = 0
            ms_pos[nms] = 0
            ms_anon[nms] = 1
            unit = -1
            if ty_kind[t] == TK_UNION:
                ms_off[nms] = 0
                if ty_size[b] > size:
                    size = ty_size[b]
            else:
                ms_off[nms] = size
                size += ty_size[b]
            next_token()
            continue
        while True:
            mname = parse_decl(b)
            mt = dtype
            bits = 0
            if tok == 58:
                next_token()
                w = constant_expression()
                k = ty_kind[mt]
                if k != TK_INT and k != TK_UINT and k != TK_BOOL and k != TK_CHAR:
                    error("bit-field has an invalid type")
                if w < 0 or w > 32 or (k == TK_BOOL and w > 1):
                    error("width of bit-field exceeds its type")
                if w == 0 and strlen(mname) > 0:
                    error("zero width for a named bit-field")
                bits = w
                if w == 0:
                    unit = -1
            elif strlen(mname) == 0:
                error("expected a member name")
            if flex == 1:
                error("flexible array member not at end of struct")
            if bits == 0 and strlen(mname) > 0:
                c = is_complete(mt)
                if c == 0:
                    if ty_kind[mt] == TK_ARRAY and ty_kind[t] == TK_STRUCT and tok == 59:
                        flex = 1
                    else:
                        error(concat("member has incomplete type: ", mname))
            off = size
            pos = 0
            if ty_kind[t] == TK_UNION:
                off = 0
                n = ty_size[mt]
                if bits > 0:
                    n = 1
                if n > size:
                    size = n
            elif bits > 0:
                if unit < 0 or unit + bits > 32:
                    unit_off = size
                    size += 1
                    unit = 0
                off = unit_off
                pos = unit
                unit += bits
            elif strlen(mname) > 0:
                unit = -1
                size += ty_size[mt]
            if strlen(mname) > 0:
                key = name_key(mname)
                if index_of(names, key) > 0:
                    error(concat("duplicate member ", mname))
                names = concat(names, key)
                nms += 1
                ms_type[nms] = mt
                ms_off[nms] = off
                ms_bits[nms] = bits
                ms_pos[nms] = pos
                ms_anon[nms] = 0
            if tok != 44:
                break
            next_token()
        expect(59, "';'")
    next_token()
    if nms == first:
        error("struct or union has no named members")
    if flex == 1 and nms == first + 1:
        error("flexible array member in a struct with no other named members")
    ty_mfirst[t] = nmemb + 1
    i = first + 1
    while i <= nms:
        nmemb += 1
        memb_type[nmemb] = ms_type[i]
        memb_off[nmemb] = ms_off[i]
        memb_bits[nmemb] = ms_bits[i]
        memb_pos[nmemb] = ms_pos[i]
        memb_anon[nmemb] = ms_anon[i]
        i += 1
    ty_len[t] = nms - first
    nms = first
    ty_mnames[t] = names
    ty_size[t] = size
    v = ty_qlist[t]
    while v != 0:
        ty_len[v] = ty_len[t]
        ty_mnames[v] = names
        ty_size[v] = size
        ty_mfirst[v] = ty_mfirst[t]
        v = ty_qnext[v]


def anon_member(t, name):
    """The anonymous member of t that has a member called name (at any depth), or 0."""
    m = ty_mfirst[t]
    last = m + ty_len[t]
    while m < last:
        if memb_anon[m] == 1:
            st = memb_type[m]
            k = member_index(st, name)
            if k > 0:
                return m
            k = anon_member(st, name)
            if k > 0:
                return m
        m += 1
    return 0


def bitf_code(m):
    """pos * 64 + width, plus 4096 for a signed bit-field."""
    c = memb_pos[m] * 64 + memb_bits[m]
    k = ty_kind[memb_type[m]]
    if k == TK_INT or k == TK_CHAR:
        c += 4096
    return c


def bitf_type(m):
    """Type of the value of bit-field member m."""
    t = memb_type[m]
    if ty_kind[t] == TK_UINT and memb_bits[m] < 32:
        return TY_INT
    return t


def bitf_value(k, v, a, bits, keep):
    """Value of the bit-field at the word (k, v, a) in a new register; keep 1 keeps the base register."""
    global top
    if keep == 0 and k == E_DEREF and v >= nactive:
        top = v
    w = top
    top += 1
    src = v
    if k == E_GLOBAL:
        at = emit(OP_LWG, w, 0, v)
        src = w
    elif k == E_DEREF:
        at = emit(OP_LW, w, v, a)
        src = w
    sg = bits // 4096
    pos = bits % 4096 // 64
    width = bits % 64
    if sg == 1:
        if width + pos < 32:
            at = emit(OP_SLLUI, w, src, 32 - width - pos)
            src = w
        at = emit(OP_SEXT, w, src, 0)
        if width < 32:
            at = emit(OP_SRI, w, w, 32 - width)
    else:
        if pos > 0:
            at = emit(OP_SRI, w, src, pos)
            src = w
        if width < 32:
            p = pow2(width)
            at = emit(OP_ANDUI, w, src, p - 1)
        elif src != w:
            at = emit(OP_MV, w, src, 0)
    return w


def bitf_store(k, v, a, bits, r):
    """Store the value in register r into the bit-field at (k, v, a); returns a register with the stored value."""
    global top
    pos = bits % 4096 // 64
    width = bits % 64
    mask = pow2(width)
    mask -= 1
    w = top
    top += 3
    f = w + 1
    src = v
    if k == E_GLOBAL:
        at = emit(OP_LWG, w, 0, v)
        src = w
    elif k == E_DEREF:
        at = emit(OP_LW, w, v, a)
        src = w
    at = emit(OP_ANDUI, f, r, mask)
    at = emit(OP_SLLUI, w + 2, f, pos)
    p = pow2(pos)
    at = emit(OP_ANDUI, w, src, TWO32 - 1 - mask * p)
    at = emit(OP_ORU, w, w, w + 2)
    if k == E_LOCAL:
        at = emit(OP_MV, v, w, 0)
    elif k == E_GLOBAL:
        at = emit(OP_SWG, w, 0, v)
    else:
        at = emit(OP_SW, w, v, a)
    if bits // 4096 == 1:
        if width < 32:
            at = emit(OP_SLLUI, f, f, 32 - width)
        at = emit(OP_SEXT, f, f, 0)
        if width < 32:
            at = emit(OP_SRI, f, f, 32 - width)
    return f


def member_index(t, name):
    key = name_key(name)
    p = index_of(ty_mnames[t], key)
    if p == 0:
        return 0
    return ty_mfirst[t] + (p - 1) // NAME_WIDTH


def skip_parens():
    """tok is the keyword before a parenthesized operand, which is skipped."""
    next_token()
    expect(40, "'('")
    nest = 1
    while nest > 0:
        if tok == T_EOF:
            error("expected ')'")
        if tok == 40:
            nest += 1
        elif tok == 41:
            nest -= 1
        next_token()


def same_word(a, b):
    if strlen(a) == strlen(b) and index_of(a, b) == 1:
        return 1
    return 0


def static_assert():
    """tok is the identifier _Static_assert."""
    global data_end, tline
    sl = tline
    next_token()
    expect(40, "'('")
    v = constant_expression()
    if tok != 44:
        error("expected ','")
    next_token()
    if tok != T_STR:
        error("expected a string literal")
    start = tval
    next_token()
    expect(41, "')'")
    i = start
    while i <= data_end:
        mem[i] = 0
        i += 1
    data_end = start - 1
    if v == 0:
        tline = sl
        error("static assertion failed")
    expect(59, "';'")


def enum_specifier():
    """tok is enum; defines the enumeration constants of a list."""
    next_token()
    if tok == T_ID:
        next_token()
    if tok != 123:
        return 0
    next_token()
    v = 0
    while tok != 125:
        if tok != T_ID:
            error("expected an enumerator name")
        name = tval
        next_token()
        if tok == 61:
            next_token()
            v = constant_expression()
            iw = is_wide(et)
            if iw == 1:
                if ea == TWO32 - 1 and v > INT_MAX:
                    v = v - TWO32
                elif ea != 0 or v > INT_MAX:
                    error("enumerator value is outside the range of int")
            elif ty_kind[et] == TK_UINT and v > INT_MAX:
                error("enumerator value is outside the range of int")
        elif v > INT_MAX:
            error("enumerator value is outside the range of int")
        define_constant(name, v)
        v += 1
        if tok != 44:
            break
        next_token()
    expect(125, "'}'")


def parameter_list():
    """tok is '('; parses the parameters into param_name/param_type and returns their count."""
    global nparam, last_pbase, last_np, plist_depth, last_pool, nfparam, last_knr
    next_token()
    pbase = nparam
    plist_depth += 1
    count = 0
    variadic = 0
    if tok == 41:
        next_token()
        plist_depth -= 1
        last_pbase = pbase
        last_np = 0
        last_pool = 0
        return 0
    last_knr = 0
    if tok == T_ID:
        sd = starts_decl()
        if sd == 0:
            while True:
                if tok != T_ID:
                    error("expected a parameter name")
                nparam += 1
                param_name[nparam] = tval
                param_reg[nparam] = 0
                param_type[nparam] = TY_INT
                count += 1
                next_token()
                if tok != 44:
                    break
                next_token()
            expect(41, "')'")
            plist_depth -= 1
            if plist_depth > 0:
                nparam = pbase
            last_pbase = pbase
            last_np = count
            last_pool = 0
            last_knr = 1
            return 0
    while True:
        if tok == T_ELLIPSIS:
            variadic = VARIADIC
            next_token()
            break
        sd = starts_decl()
        if sd == 0:
            error("expected a parameter type")
        b = specifiers()
        if storage != S_NONE or func_spec == 1:
            error("storage class or function specifier in a parameter declaration")
        rg = reg_spec
        if b == TY_VOID and tok == 41 and count == 0:
            break
        name = parse_decl(b)
        t = dtype
        if ty_kind[t] == TK_ARRAY:
            t = pointer_to(ty_base[t])
        elif ty_kind[t] == TK_FUNC:
            t = pointer_to(t)
        if ty_kind[t] == TK_VOID:
            error("parameter has void type")
        nparam += 1
        param_name[nparam] = name
        param_type[nparam] = t
        param_reg[nparam] = rg
        count += 1
        if tok != 44:
            break
        next_token()
    expect(41, "')'")
    plist_depth -= 1
    last_pool = nfparam + 1
    i = 1
    while i <= count:
        nfparam += 1
        fparam[nfparam] = unq(param_type[pbase + i])
        i += 1
    if plist_depth > 0:
        nparam = pbase
    last_pbase = pbase
    last_np = count
    return count + variadic


def declarator():
    """Parses a (possibly abstract) declarator, appends its type operations to dop and returns the name."""
    global ndop, decl_depth, own_set, own_pbase, own_np, own_knr, last_pbase, last_np, last_knr
    if decl_depth == 0:
        own_set = 0
    decl_depth += 1
    nptr = 0
    pq = 0
    scale = 1
    q = 0
    while tok == 42 or tok == K_CONST or tok == K_VOLATILE or tok == K_RESTRICT:
        if tok == 42:
            if nptr > 0:
                pq += q * scale
                scale = scale * 8
            nptr += 1
            q = 0
        elif nptr == 0:
            error("qualifier before the first '*' of a declarator")
        elif tok == K_CONST:
            q = qual_or(q, 1)
        elif tok == K_VOLATILE:
            q = qual_or(q, 2)
        else:
            q = qual_or(q, 4)
        next_token()
    pq += q * scale
    name = ""
    inner_start = ndop
    direct = 0
    if tok == T_ID:
        name = tval
        direct = 1
        next_token()
    elif tok == 40:
        nested = paren_starts_declarator()
        if nested == 1:
            next_token()
            name = declarator()
            expect(41, "')'")
    inner_end = ndop
    while True:
        if tok == 91:
            next_token()
            n = -1
            while tok == K_STATIC or tok == K_CONST or tok == K_VOLATILE or tok == K_RESTRICT:
                next_token()
            if tok == 42:
                next_token()
            elif tok != 93:
                n = constant_expression()
                if n <= 0:
                    error("array size must be positive")
            expect(93, "']'")
            ndop += 1
            dop_kind[ndop] = D_ARRAY
            dop_arg[ndop] = n
        elif tok == 40:
            np = parameter_list()
            ndop += 1
            dop_kind[ndop] = D_FUNC
            dop_arg[ndop] = np
            dop_pool[ndop] = last_pool
            if direct == 1 and own_set == 0 and plist_depth == 0:
                own_set = 1
                own_pbase = last_pbase
                own_np = last_np
                own_knr = last_knr
        else:
            break
        direct = 0
    # application order: pointers, suffixes from right to left, then the nested declarator
    k = 0
    i = 1
    while i <= nptr:
        k += 1
        tmp_kind[k] = D_PTR
        tmp_arg[k] = pq % 8
        pq = pq // 8
        i += 1
    j = ndop
    while j > inner_end:
        k += 1
        tmp_kind[k] = dop_kind[j]
        tmp_arg[k] = dop_arg[j]
        tmp_pool[k] = dop_pool[j]
        j -= 1
    j = inner_start + 1
    while j <= inner_end:
        k += 1
        tmp_kind[k] = dop_kind[j]
        tmp_arg[k] = dop_arg[j]
        tmp_pool[k] = dop_pool[j]
        j += 1
    j = 1
    while j <= k:
        dop_kind[inner_start + j] = tmp_kind[j]
        dop_arg[inner_start + j] = tmp_arg[j]
        dop_pool[inner_start + j] = tmp_pool[j]
        j += 1
    ndop = inner_start + k
    decl_depth -= 1
    if decl_depth == 0 and own_set == 1:
        last_pbase = own_pbase
        last_np = own_np
        last_knr = own_knr
    return name


def parse_decl(base):
    """Declarator applied to base; returns the name and leaves the type in dtype."""
    global ndop, dtype
    start = ndop
    name = declarator()
    t = base
    i = start + 1
    while i <= ndop:
        k = dop_kind[i]
        if k == D_PTR:
            t = pointer_to(t)
            if dop_arg[i] != 0:
                t = qualified(t, dop_arg[i])
        elif k == D_ARRAY:
            t = array_of(t, dop_arg[i])
        else:
            t = function_returning(t, dop_arg[i])
            ty_params[t] = dop_pool[i]
        i += 1
    ndop = start
    dtype = t
    return name


def type_name():
    """Type name in a cast or sizeof; returns the type."""
    b = specifiers()
    if storage != S_NONE or func_spec == 1:
        error("storage class or function specifier in a type name")
    name = parse_decl(b)
    if strlen(name) > 0:
        error("unexpected name in a type name")
    return dtype


# ---------------------------------------------------------------------------
# Code emission


def emit(o, a, b, c):
    global frame_size
    if length(op) >= LIST_LIMIT and lib_info[3] == 0:
        error("program too large: more than 5000 instructions")
    push(op, o)
    push(fa, a)
    push(fb, b)
    push(fc, c)
    push(frame, 0)
    if top > frame_size:
        frame_size = top
    m = reg_mask[o + 1]
    if m % 2 == 1 and a >= frame_size:
        frame_size = a + 1
    if m // 2 % 2 == 1 and b >= frame_size:
        frame_size = b + 1
    if m // 4 % 2 == 1 and c >= frame_size:
        frame_size = c + 1
    if m // 8 % 2 == 1 and a + 1 >= frame_size:
        frame_size = a + 2
    if m // 16 % 2 == 1 and a + 2 >= frame_size:
        frame_size = a + 3
    return length(op)


def truncate_code(n):
    """Remove the code emitted after code index n."""
    global nfaddr
    while nfaddr > 0 and faddr_at[nfaddr] > n:
        nfaddr -= 1
    while length(op) > n:
        pop(op)
        pop(fa)
        pop(fb)
        pop(fc)
        pop(frame)


def emit_function_address(r, s):
    global nfixup, nfaddr
    if global_kind[s] == G_SYSCALL:
        error("cannot take the address of a builtin function")
    at = emit(OP_LI, r, 0, global_value[s])
    nfaddr += 1
    faddr_at[nfaddr] = at
    if global_value[s] == 0:
        nfixup += 1
        fixup_at[nfixup] = at
        fixup_sym[nfixup] = s


def free_desc():
    """Release the temporaries held by the current descriptor."""
    global top
    if (ek == E_TEMP or ek == E_DEREF or ek == E_PAIR or (ek == E_BITF and eb == E_DEREF)) and ev >= nactive:
        top = ev
    elif ek == E_CMP:
        if eimm == 0 and eb >= nactive and eb < top:
            top = eb
        if ea >= nactive and ea < top:
            top = ea


def static_copy():
    """An array in temporary registers (a member of a struct returned by a call) copied to static storage, so
    that its address stays valid while other calls use those registers; the descriptor becomes that address."""
    global ek, ev, data_end
    n = ty_size[et]
    addr = data_end + 1
    if addr + n > LIST_LIMIT:
        error("global data does not fit in memory")
    data_end += n
    i = 0
    while i < n:
        at = emit(OP_SWG, ev + i, 0, addr + i)
        i += 1
    ek = E_CONST
    ev = addr
    return 0


def rvalue():
    """Convert an array or function designator to a pointer to its first element or to itself; a value has no
    qualifiers."""
    global ek, ev, et, top
    u = ty_unq[et]
    if u != 0:
        et = u
    k = ty_kind[et]
    if k == TK_ARRAY:
        elem = ty_base[et]
        if ek == E_LOCAL and ev >= nactive:
            x = static_copy()
        elif ek == E_LOCAL:
            ek = E_FRAME
        elif ek == E_GLOBAL:
            ek = E_CONST
        elif ek == E_DEREF:
            if ea == 0:
                if ev >= nactive:
                    ek = E_TEMP
                else:
                    ek = E_REG
            else:
                b = ev
                if b >= nactive:
                    top = b
                d = top
                top += 1
                at = emit(OP_ADDI, d, b, ea)
                ek = E_TEMP
                ev = d
        p = pointer_to(elem)
        et = p
    elif k == TK_FUNC:
        if ek == E_DEREF:
            if ev >= nactive:
                ek = E_TEMP
            else:
                ek = E_REG
        p = pointer_to(et)
        et = p
    return 0


def to_reg():
    """Put the current value in a register; returns it and makes the descriptor a register."""
    global ek, ev, top
    x = rvalue()
    ir = is_multi(et)
    if ir == 1:
        error("struct, union or long long used where a word is required")
    if ek == E_LOCAL or ek == E_TEMP or ek == E_REG:
        return ev
    if ek == E_BITF:
        r = bitf_value(eb, ev, ea, eimm, 0)
        ek = E_TEMP
        ev = r
        return r
    if ek == E_VOID:
        error("void value not ignored as it ought to be")
    if ek == E_CMP:
        c = ev
        form = F_SET
        if eimm == 1:
            form = F_SETI
        free_desc()
        r = top
        top += 1
        at = emit(cond_op[form * 6 + c + 1], r, ea, eb)
        ek = E_TEMP
        ev = r
        return r
    if ek == E_DEREF:
        b = ev
        if b >= nactive:
            top = b
        r = top
        top += 1
        at = emit(OP_LW, r, b, ea)
        ek = E_TEMP
        ev = r
        return r
    r = top
    top += 1
    if ek == E_CONST:
        at = emit(OP_LI, r, 0, ev)
    elif ek == E_GLOBAL:
        at = emit(OP_LWG, r, 0, ev)
    elif ek == E_FRAME:
        at = emit(OP_LEA, r, 0, ev)
    else:
        emit_function_address(r, ev)
    ek = E_TEMP
    ev = r
    return r


def move_to(r):
    """Put the current value in register r."""
    global ek, ev
    x = rvalue()
    ir = is_multi(et)
    if ir == 1:
        error("struct, union or long long used where a word is required")
    if ek == E_VOID:
        error("void value not ignored as it ought to be")
    if ek == E_BITF:
        x = to_reg()
    if ek == E_CONST:
        at = emit(OP_LI, r, 0, ev)
    elif ek == E_GLOBAL:
        at = emit(OP_LWG, r, 0, ev)
    elif ek == E_FRAME:
        at = emit(OP_LEA, r, 0, ev)
    elif ek == E_FUNC:
        emit_function_address(r, ev)
    elif ek == E_DEREF:
        at = emit(OP_LW, r, ev, ea)
    elif ek == E_CMP:
        form = F_SET
        if eimm == 1:
            form = F_SETI
        at = emit(cond_op[form * 6 + ev + 1], r, ea, eb)
    elif ev != r:
        at = emit(OP_MV, r, ev, 0)
    ek = E_TEMP
    ev = r


def copy_record(dk, dv, da):
    """Copy the current struct or union value to the lvalue (dk, dv, da) word by word with LW and SW."""
    global top
    if ek == E_CONST:
        r = wide_regs()
    n = ty_size[et]
    ps = top
    top += 1
    if ek == E_LOCAL or ek == E_PAIR:
        at = emit(OP_LEA, ps, 0, ev)
    elif ek == E_GLOBAL:
        at = emit(OP_LI, ps, 0, ev)
    elif ek == E_DEREF:
        at = emit(OP_ADDI, ps, ev, ea)
    else:
        error("invalid struct or union value")
    pd = top
    dd = 0
    if dk == E_LOCAL:
        top += 1
        at = emit(OP_LEA, pd, 0, dv)
    elif dk == E_GLOBAL:
        top += 1
        at = emit(OP_LI, pd, 0, dv)
    else:
        pd = dv
        dd = da
    w = top
    top += 1
    i = 0
    while i < n:
        at = emit(OP_LW, w, ps, i)
        at = emit(OP_SW, w, pd, dd + i)
        i += 1


def wide_regs():
    """Put the current long long value in two registers; returns the first."""
    global ek, ev, top
    if ek == E_PAIR or ek == E_LOCAL:
        return ev
    r = top
    top += 2
    if ek == E_CONST:
        at = emit(OP_LI, r, 0, ev)
        at = emit(OP_LI, r + 1, 0, ea)
    elif ek == E_GLOBAL:
        at = emit(OP_LWG, r, 0, ev)
        at = emit(OP_LWG, r + 1, 0, ev + 1)
    elif ek == E_DEREF:
        at = emit(OP_LW, r, ev, ea)
        at = emit(OP_LW, r + 1, ev, ea + 1)
    else:
        error("invalid long long value")
    ek = E_PAIR
    ev = r
    return r


def store_wide(dk, dv, da):
    """Store the current long long value into the lvalue (dk, dv, da)."""
    r = wide_regs()
    if dk == E_LOCAL:
        at = emit(OP_MV, dv, r, 0)
        at = emit(OP_MV, dv + 1, r + 1, 0)
    elif dk == E_GLOBAL:
        at = emit(OP_SWG, r, 0, dv)
        at = emit(OP_SWG, r + 1, 0, dv + 1)
    else:
        at = emit(OP_SW, r, dv, da)
        at = emit(OP_SW, r + 1, dv, da + 1)


def runtime_call(name, a, an, b, bn):
    """Call the runtime function name with the values in registers a (an words) and b (bn words, 0 for none)."""
    global top
    if pp_mode == 1:
        return 0
    s = find_global(name)
    if global_kind[s] == G_LAZY:
        declare_lazy(s)
    fty = global_type[s]
    ret = ty_base[fty]
    space = -1
    off = 0
    rr = is_multi(ret)
    if rr == 1:
        space = top
        top += ty_size[ret]
        off = 1
    base = top
    i = 0
    while i < an:
        at = emit(OP_MV, base + 2 + off + i, a + i, 0)
        i += 1
    off += an
    i = 0
    while i < bn:
        at = emit(OP_MV, base + 2 + off + i, b + i, 0)
        i += 1
    if rr == 1:
        at = emit(OP_LEA, base + 2, 0, space)
    emit_call(s, 0, base, fty, space)


def convert_wide(t):
    """convert() when the value or t is a long long type."""
    global ek, ev, ea, et, top
    fw = is_wide(et)
    tw = is_wide(t)
    if fw == 1 and tw == 1:
        et = t
        return 0
    if tw == 1:
        k = ty_kind[et]
        if k == TK_DOUBLE and ek == E_CONST:
            w_fromd(ev)
            ev = wres_lo
            ea = wres_hi
            et = t
            return 0
        if k == TK_DOUBLE:
            r = to_reg()
            if ty_kind[t] == TK_ULLONG:
                runtime_call("__dtoull", r, 1, 0, 0)
            else:
                runtime_call("__dtoll", r, 1, 0, 0)
            et = t
            return 0
        if k != TK_INT and k != TK_CHAR and k != TK_UINT and k != TK_BOOL and k != TK_PTR:
            error("invalid conversion to long long")
        sgn = 1
        if k == TK_UINT or k == TK_BOOL or k == TK_PTR:
            sgn = 0
        if ek == E_CONST:
            hi = 0
            if sgn == 1 and ev < 0:
                hi = TWO32 - 1
            v = to_u(ev)
            ev = v
            ea = hi
            et = t
            return 0
        r = to_reg()
        free_desc()
        d = top
        top += 2
        if sgn == 1:
            at = emit(OP_SRI, d + 1, r, 31)
            at = emit(OP_ADDUI, d + 1, d + 1, 0)
            at = emit(OP_ADDUI, d, r, 0)
        else:
            at = emit(OP_MV, d, r, 0)
            at = emit(OP_LI, d + 1, 0, 0)
        ek = E_PAIR
        ev = d
        et = t
        return 0
    k = ty_kind[t]
    if k == TK_DOUBLE:
        if ek == E_CONST:
            sgn = 0
            if ty_kind[et] == TK_LLONG:
                sgn = 1
            v = w_tod(ev, ea, sgn)
            ev = v
        else:
            r = wide_regs()
            if ty_kind[et] == TK_ULLONG:
                runtime_call("__ulltod", r, 2, 0, 0)
            else:
                runtime_call("__lltod", r, 2, 0, 0)
        et = t
        return 0
    if k == TK_BOOL:
        if ek == E_CONST:
            if ev != 0 or ea != 0:
                ev = 1
        else:
            r = wide_regs()
            free_desc()
            d = top
            top += 1
            at = emit(OP_ORU, d, r, r + 1)
            at = emit(OP_SNEI, d, d, 0)
            ek = E_TEMP
            ev = d
        et = t
        return 0
    if k != TK_INT and k != TK_CHAR and k != TK_UINT and k != TK_PTR:
        error("invalid conversion of a long long value")
    if ek == E_CONST:
        if k == TK_INT or k == TK_CHAR:
            v = to_s(ev)
            ev = v
    else:
        r = wide_regs()
        free_desc()
        d = top
        top += 1
        if k == TK_INT or k == TK_CHAR:
            at = emit(OP_SEXT, d, r, 0)
        else:
            at = emit(OP_MV, d, r, 0)
        ek = E_TEMP
        ev = d
    et = t


def convert(t):
    """Convert the current value to scalar type t: signed and unsigned integers differ in range."""
    global ek, ev, et, top
    x = rvalue()
    fw = is_wide(et)
    tw = is_wide(t)
    if fw == 1 or tw == 1:
        convert_wide(t)
        return 0
    if ty_kind[t] == TK_BOOL and ty_kind[et] != TK_BOOL:
        sc = is_scalar(et)
        if sc == 1:
            if ek == E_CONST:
                if ev != 0:
                    ev = 1
            elif ek != E_CMP:
                r = to_reg()
                free_desc()
                d = top
                top += 1
                at = emit(OP_SNEI, d, r, 0)
                ek = E_TEMP
                ev = d
        et = t
        return 0
    if ty_kind[et] == TK_DOUBLE and ty_kind[t] != TK_DOUBLE:
        ii = is_integer(t)
        if ii == 0:
            error("invalid conversion of a floating value")
        if ek == E_CONST:
            v = ftoi(ev)
            ev = v
        else:
            r = to_reg()
            free_desc()
            d = top
            top += 1
            at = emit(OP_FTOI, d, r, 0)
            ek = E_TEMP
            ev = d
        et = TY_INT
    if ty_kind[t] == TK_DOUBLE:
        if ty_kind[et] == TK_PTR:
            error("invalid conversion of a pointer to a floating type")
        et = t
        return 0
    a = is_integer(et)
    b = is_integer(t)
    if a == 1 and b == 1 and ek != E_CMP:
        fu = 0
        if ty_kind[et] == TK_UINT:
            fu = 1
        tu = 0
        if ty_kind[t] == TK_UINT:
            tu = 1
        if fu != tu:
            if ek == E_CONST:
                if tu == 1:
                    v = to_u(ev)
                else:
                    v = to_s(ev)
                ev = v
            else:
                r = to_reg()
                free_desc()
                d = top
                top += 1
                if tu == 1:
                    at = emit(OP_ADDUI, d, r, 0)
                else:
                    at = emit(OP_SEXT, d, r, 0)
                ek = E_TEMP
                ev = d
    et = t


def jump_if(sense):
    """Branch when the current value is true (sense 1) or false (sense 0).
    Returns the code index whose target must be patched, or 0 when no branch is needed."""
    global ek, ev, et, top
    x = rvalue()
    iw = is_wide(et)
    if iw == 1:
        x = convert(TY_BOOL)
    if ek == E_CONST:
        if (ev != 0 and sense == 1) or (ev == 0 and sense == 0):
            at = emit(OP_J, 0, 0, 0)
            return at
        return 0
    if ek == E_CMP:
        c = ev
        if sense == 0:
            if c < 2:
                c = 1 - c
            else:
                c = 7 - c
        form = F_BR
        if eimm == 1:
            form = F_BRI
        free_desc()
        at = emit(cond_op[form * 6 + c + 1], ea, eb, 0)
        ek = E_VOID
        return at
    r = to_reg()
    free_desc()
    if sense == 1:
        at = emit(OP_BNEI, r, 0, 0)
    else:
        at = emit(OP_BEQI, r, 0, 0)
    ek = E_VOID
    return at


def patch(at, target):
    if at != 0:
        fc[at] = target


def store(lk, lv, la):
    """Store the current value into the lvalue (lk, lv, la); the descriptor becomes the stored value."""
    global ek, ev
    if lk == E_LOCAL:
        move_to(lv)
        ek = E_LOCAL
        ev = lv
        return 0
    r = to_reg()
    if lk == E_GLOBAL:
        at = emit(OP_SWG, r, 0, lv)
    else:
        at = emit(OP_SW, r, lv, la)
    return 0


def load_lvalue(lk, lv, la):
    """Register holding the value of the lvalue (lk, lv, la)."""
    global top
    if lk == E_LOCAL:
        return lv
    r = top
    top += 1
    if lk == E_GLOBAL:
        at = emit(OP_LWG, r, 0, lv)
    else:
        at = emit(OP_LW, r, lv, la)
    return r


def check_lvalue():
    if ek != E_LOCAL and ek != E_GLOBAL and ek != E_DEREF and ek != E_BITF:
        error("lvalue required")
    k = ty_kind[et]
    if k == TK_ARRAY or k == TK_FUNC or k == TK_VOID:
        error("assignment to an array, a function or void")
    c = is_const(et)
    if c == 1:
        error("assignment of a read-only location")


# ---------------------------------------------------------------------------
# Expressions


def bitop(t, a, b):
    """a & b, a | b or a ^ b (t is the operator) of the words a and b, as a word."""
    x = to_u(a)
    y = to_u(b)
    r = 0
    p = 1
    i = 0
    while i < 32:
        xb = x % 2
        yb = y % 2
        bit = 0
        if t == 38 and xb == 1 and yb == 1:
            bit = 1
        elif t == 124 and (xb == 1 or yb == 1):
            bit = 1
        elif t == 94 and xb != yb:
            bit = 1
        r += bit * p
        p = p * 2
        x = x // 2
        y = y // 2
        i += 1
    return r


def fold(t, a, b):
    """Constant folding for the integer operator t; sets the descriptor."""
    global ek, ev
    ek = E_CONST
    if t == 38 or t == 124 or t == 94:
        v = bitop(t, a, b)
        ev = to_s(v)
    elif t == T_SHL:
        n = b % 32
        p = pow2(n)
        v = to_u(a)
        ev = to_s(v % (TWO32 // p) * p)
    elif t == T_SHR:
        p = pow2(b % 32)
        ev = a // p
    elif t == 43:
        ev = a + b
    elif t == 45:
        ev = a - b
    elif t == 42:
        ev = a * b
    elif t == 47 or t == 37:
        q = a // b
        if q < 0 and q * b != a:
            q += 1
        if t == 47:
            ev = q
        else:
            ev = a - b * q
    else:
        return 0
    return 1


def compare_const(c, a, b):
    r = 0
    if c == C_EQ and a == b:
        r = 1
    elif c == C_NE and a != b:
        r = 1
    elif c == C_LT and a < b:
        r = 1
    elif c == C_LE and a <= b:
        r = 1
    elif c == C_GT and a > b:
        r = 1
    elif c == C_GE and a >= b:
        r = 1
    return r


def scale(s):
    """Multiply the current integer value by s."""
    global ek, ev, top
    x = rvalue()
    if s == 1:
        return 0
    if ek == E_CONST:
        ev = ev * s
        return 0
    r = to_reg()
    free_desc()
    d = top
    top += 1
    at = emit(OP_MULI, d, r, s)
    ek = E_TEMP
    ev = d
    return 0


def arith(t, lk, lv, uns):
    """Integer operator t on the left operand (lk, lv) and the current value; uns 1 for unsigned operands."""
    global ek, ev, top
    if lk == E_CONST and ek == E_CONST:
        if (t == 47 or t == 37) and ev == 0:
            pass
        else:
            ok = fold(t, lv, ev)
            if ok == 1:
                if uns == 1:
                    v = to_u(ev)
                    ev = v
                return 0
    rop = op_reg[t + 1]
    iop = op_imm[t + 1]
    if uns == 1:
        rop = op_ureg[t + 1]
        iop = op_uimm[t + 1]
    if lk == E_CONST and (t == 43 or t == 42 or t == 38 or t == 124 or t == 94):
        r = to_reg()
        if r >= nactive:
            top = r
        d = top
        top += 1
        at = emit(iop, d, r, lv)
        ek = E_TEMP
        ev = d
        return 0
    if lk == E_CONST:
        r = to_reg()
        lreg = top
        top += 1
        at = emit(OP_LI, lreg, 0, lv)
        if r >= nactive:
            top = r
        else:
            top = lreg
        d = top
        top += 1
        at = emit(rop, d, lreg, r)
        ek = E_TEMP
        ev = d
        return 0
    if ek == E_CONST:
        b = ev
        if lv >= nactive:
            top = lv
        d = top
        top += 1
        at = emit(iop, d, lv, b)
        ek = E_TEMP
        ev = d
        return 0
    r = to_reg()
    if r >= nactive:
        top = r
    if lv >= nactive and lv < top:
        top = lv
    d = top
    top += 1
    at = emit(rop, d, lv, r)
    ek = E_TEMP
    ev = d
    return 0


def farith(t, lk, lv):
    """Floating operator t (+ - * /) on the left operand (lk, lv) and the current value."""
    global ek, ev, et, top
    if lk == E_CONST and ek == E_CONST:
        v = 0
        if t == 43:
            v = fadd(lv, ev)
        elif t == 45:
            v = fsub(lv, ev)
        elif t == 42:
            v = fmul(lv, ev)
        else:
            fdiv_to(lv, ev)
            v = fres[1]
        ev = v
        et = TY_DOUBLE
        return 0
    r = to_reg()
    lreg = lv
    if lk == E_CONST:
        lreg = top
        top += 1
        at = emit(OP_LI, lreg, 0, lv)
    if r >= nactive:
        top = r
    if lreg >= nactive and lreg < top:
        top = lreg
    d = top
    top += 1
    fop = F_OPS[47]
    if t == 43:
        fop = F_OPS[43]
    elif t == 45:
        fop = F_OPS[45]
    elif t == 42:
        fop = F_OPS[42]
    at = emit(fop, d, lreg, r)
    ek = E_TEMP
    ev = d
    et = TY_DOUBLE


def widen_left():
    """The integer left operand widened to a long long pair above top, so that the right operand below top
    stays intact."""
    global ek, ev, et, top
    k = ty_kind[et]
    r = to_reg()
    d = top
    top += 2
    if k == TK_UINT or k == TK_BOOL or k == TK_PTR:
        at = emit(OP_MV, d, r, 0)
        at = emit(OP_LI, d + 1, 0, 0)
        et = TY_ULLONG
    else:
        at = emit(OP_SRI, d + 1, r, 31)
        at = emit(OP_ADDUI, d + 1, d + 1, 0)
        at = emit(OP_ADDUI, d, r, 0)
        et = TY_LLONG
    ek = E_PAIR
    ev = d
    return 0


def convert_left(lk, lv, lh, lt, t):
    """Convert the left operand (lk, lv, lh) of type lt to t; the result is in conv_k, conv_v, conv_h."""
    global ek, ev, ea, eb, eimm, et, conv_k, conv_v, conv_h
    sk = ek
    sv = ev
    sa = ea
    sb = eb
    si = eimm
    st = et
    ek = lk
    ev = lv
    ea = lh
    et = lt
    iw = is_wide(t)
    fw = is_wide(lt)
    k = ty_kind[lt]
    if iw == 1 and fw == 0 and lk != E_CONST and k != TK_DOUBLE:
        x = widen_left()
    x = convert(t)
    if iw == 1:
        if ek != E_CONST and ek != E_LOCAL:
            r = wide_regs()
    elif ek != E_CONST and ek != E_LOCAL and ek != E_REG:
        r = to_reg()
    conv_k = ek
    conv_v = ev
    conv_h = ea
    ek = sk
    ev = sv
    ea = sa
    eb = sb
    eimm = si
    et = st


# ---------------------------------------------------------------------------
# long long: a value is two words (lo, hi) in [0, 2^32), lo first


def pow2(n):
    p = 1
    while n > 0:
        p = p * 2
        n -= 1
    return p


def mulmod32(x, y):
    """x * y mod 2^32"""
    x1 = x // 65536
    x0 = x - x1 * 65536
    return (x0 * y + (x1 * y) % 65536 * 65536) % TWO32


def w_add(al, ah, bl, bh):
    global wres_lo, wres_hi
    lo = al + bl
    c = 0
    if lo >= TWO32:
        lo -= TWO32
        c = 1
    hi = ah + bh + c
    if hi >= TWO32:
        hi -= TWO32
    wres_lo = lo
    wres_hi = hi


def w_sub(al, ah, bl, bh):
    global wres_lo, wres_hi
    lo = al - bl
    c = 0
    if lo < 0:
        lo += TWO32
        c = 1
    hi = ah - bh - c
    if hi < 0:
        hi += TWO32
    wres_lo = lo
    wres_hi = hi


def w_mul(al, ah, bl, bh):
    global wres_lo, wres_hi
    a1 = al // 65536
    a0 = al - a1 * 65536
    b1 = bl // 65536
    b0 = bl - b1 * 65536
    mid = a0 * b1 + a1 * b0
    m1 = mid // 65536
    lo = a0 * b0 + (mid - m1 * 65536) * 65536
    c = lo // TWO32
    x = mulmod32(al, bh)
    y = mulmod32(ah, bl)
    wres_lo = lo - c * TWO32
    wres_hi = (a1 * b1 + m1 + c + x + y) % TWO32


def w_shl(al, ah, n):
    global wres_lo, wres_hi
    if n >= 32:
        p = pow2(n - 32)
        wres_hi = al % (TWO32 // p) * p
        wres_lo = 0
    else:
        p = pow2(n)
        q = TWO32 // p
        wres_hi = ah % q * p + al // q
        wres_lo = al % q * p


def w_shr(al, ah, n, sgn):
    global wres_lo, wres_hi
    h = ah
    if sgn == 1 and ah > INT_MAX:
        h = ah - TWO32
    if n >= 32:
        p = pow2(n - 32)
        lo = h // p
        hi = 0
        if h < 0:
            hi = -1
    else:
        p = pow2(n)
        lo = al // p + h % p * (TWO32 // p)
        hi = h // p
    x = to_u(lo)
    y = to_u(hi)
    wres_lo = x
    wres_hi = y


def w_less(al, ah, bl, bh, sgn):
    x = ah
    y = bh
    if sgn == 1:
        x = to_s(ah)
        y = to_s(bh)
    if x < y:
        return 1
    if x == y and al < bl:
        return 1
    return 0


def w_udiv(al, ah, bl, bh):
    """Quotient in wres_lo, wres_hi and remainder in wrem_lo, wrem_hi; b is not 0."""
    global wres_lo, wres_hi, wrem_lo, wrem_hi
    xl = al
    xh = ah
    ql = 0
    qh = 0
    rl = 0
    rh = 0
    i = 0
    while i < 64:
        bit = xh // 2147483648
        xh = xh % 2147483648 * 2 + xl // 2147483648
        xl = xl % 2147483648 * 2
        rh = rh * 2 + rl // 2147483648
        rl = rl % 2147483648 * 2 + bit
        qh = qh % 2147483648 * 2 + ql // 2147483648
        ql = ql % 2147483648 * 2
        if rh > bh or (rh == bh and rl >= bl):
            rl = rl - bl
            rh = rh - bh
            if rl < 0:
                rl += TWO32
                rh -= 1
            ql += 1
        i += 1
    wres_lo = ql
    wres_hi = qh
    wrem_lo = rl
    wrem_hi = rh


def w_divide(t, al, ah, bl, bh, sgn):
    """a / b (t is '/') or a % b (t is '%'); b is not 0."""
    global wres_lo, wres_hi
    xl = al
    xh = ah
    yl = bl
    yh = bh
    na = 0
    nb = 0
    if sgn == 1 and xh > INT_MAX:
        na = 1
        w_sub(0, 0, xl, xh)
        xl = wres_lo
        xh = wres_hi
    if sgn == 1 and yh > INT_MAX:
        nb = 1
        w_sub(0, 0, yl, yh)
        yl = wres_lo
        yh = wres_hi
    w_udiv(xl, xh, yl, yh)
    neg = 0
    if na != nb:
        neg = 1
    if t == 37:
        wres_lo = wrem_lo
        wres_hi = wrem_hi
        neg = na
    if neg == 1:
        w_sub(0, 0, wres_lo, wres_hi)


def w_tod(al, ah, sgn):
    """The long long (al, ah) rounded to the nearest double, ties to even."""
    xl = al
    xh = ah
    neg = 0
    if sgn == 1 and ah > INT_MAX:
        neg = 1
        w_sub(0, 0, al, ah)
        xl = wres_lo
        xh = wres_hi
    k = 0
    p = 1
    while xh // p >= 2097152:
        p = p * 2
        k += 1
    m = xh * TWO32 + xl
    if k > 0:
        w_shr(xl, xh, k, 0)
        m = wres_hi * TWO32 + wres_lo
        rem = xl % p
        half = p // 2
        if rem > half or (rem == half and m % 2 == 1):
            m += 1
        m = fmul(m, p)
    if neg == 1:
        m = fsub(0, m)
    return m


def w_fromd(x):
    """wres_lo, wres_hi = the double x rounded toward zero, |x| < 2^64."""
    v = ftoi(x)
    neg = 0
    if v < 0:
        neg = 1
        v = fsub(0, v)
    k = 0
    u = 1
    while v >= 9007199254740992 * u:
        u = u * 2
        k += 1
    m = v
    if k > 0:
        fdiv_to(v, u)
        m = ftoi(fres[1])
    hi = m // TWO32
    lo = m - hi * TWO32
    w_shl(lo, hi, k)
    if neg == 1:
        w_sub(0, 0, wres_lo, wres_hi)


def low_temp(a, b):
    """The lower of the temporary register pairs a and b, or top when neither is temporary."""
    d = top
    if a >= nactive and a < d:
        d = a
    if b >= nactive and b < d:
        d = b
    return d


def wide_result(d):
    """Move the long long result of a runtime call down to registers d, d + 1."""
    global ev, top
    if ev != d:
        at = emit(OP_MV, d, ev, 0)
        at = emit(OP_MV, d + 1, ev + 1, 0)
        ev = d
    top = d + 2


def wide_binary(t, lk, lv, lh, lt):
    """binary_op() for long long operands."""
    global ek, ev, ea, eb, eimm, et, top, wres_lo, wres_hi
    kind = op_kind[t + 1]
    if t == T_SHL or t == T_SHR:
        rt = lt
        x = convert(TY_INT)
        sgn = 0
        if ty_kind[lt] == TK_LLONG:
            sgn = 1
        if lk == E_CONST and ek == E_CONST:
            n = ev % 64
            if t == T_SHL:
                w_shl(lv, lh, n)
            else:
                w_shr(lv, lh, n, sgn)
            ev = wres_lo
            ea = wres_hi
            et = rt
            return 0
        b = to_reg()
        a = lv
        if lk == E_CONST:
            a = top
            top += 2
            at = emit(OP_LI, a, 0, lv)
            at = emit(OP_LI, a + 1, 0, lh)
        d = low_temp(a, b)
        name = "__shlll"
        if t == T_SHR and sgn == 1:
            name = "__shrll"
        elif t == T_SHR:
            name = "__shrull"
        runtime_call(name, a, 2, b, 1)
        wide_result(d)
        et = rt
        return 0
    rt = TY_LLONG
    if ty_kind[lt] == TK_ULLONG or ty_kind[et] == TK_ULLONG:
        rt = TY_ULLONG
    x = convert(rt)
    convert_left(lk, lv, lh, lt, rt)
    lk = conv_k
    lv = conv_v
    lh = conv_h
    sgn = 0
    if rt == TY_LLONG:
        sgn = 1
    if lk == E_CONST and ek == E_CONST:
        bl = ev
        bh = ea
        if kind == O_CMP:
            c = op_reg[t + 1]
            less = w_less(lv, lh, bl, bh, sgn)
            more = w_less(bl, bh, lv, lh, sgn)
            r = 0
            if c == C_EQ and less == 0 and more == 0:
                r = 1
            elif c == C_NE and (less == 1 or more == 1):
                r = 1
            elif c == C_LT and less == 1:
                r = 1
            elif c == C_GT and more == 1:
                r = 1
            elif c == C_LE and more == 0:
                r = 1
            elif c == C_GE and less == 0:
                r = 1
            ev = r
            et = TY_INT
            return 0
        done = 1
        if t == 38 or t == 124 or t == 94:
            x = bitop(t, lv, bl)
            y = bitop(t, lh, bh)
            wres_lo = x
            wres_hi = y
        elif t == 43:
            w_add(lv, lh, bl, bh)
        elif t == 45:
            w_sub(lv, lh, bl, bh)
        elif t == 42:
            w_mul(lv, lh, bl, bh)
        elif (t == 47 or t == 37) and (bl != 0 or bh != 0):
            w_divide(t, lv, lh, bl, bh, sgn)
        else:
            done = 0
        if done == 1:
            ev = wres_lo
            ea = wres_hi
            et = rt
            return 0
    b = wide_regs()
    a = lv
    if lk == E_CONST:
        a = top
        top += 2
        at = emit(OP_LI, a, 0, lv)
        at = emit(OP_LI, a + 1, 0, lh)
    d = low_temp(a, b)
    if kind == O_CMP:
        c = op_reg[t + 1]
        s = top
        top += 5
        if c == C_EQ or c == C_NE:
            at = emit(OP_XORU, s, a, b)
            at = emit(OP_XORU, s + 1, a + 1, b + 1)
            at = emit(OP_ORU, d, s, s + 1)
            ev = c
        else:
            p = a
            q = b
            ev = C_NE
            if c == C_GT or c == C_LE:
                p = b
                q = a
            if c == C_LE or c == C_GE:
                ev = C_EQ
            hp = p + 1
            hq = q + 1
            if sgn == 1:
                at = emit(OP_SEXT, s, p + 1, 0)
                at = emit(OP_SEXT, s + 1, q + 1, 0)
                hp = s
                hq = s + 1
            at = emit(OP_SLT, s + 2, hp, hq)
            at = emit(OP_SEQ, s + 3, hp, hq)
            at = emit(OP_SLT, s + 4, p, q)
            at = emit(OP_MUL, s + 3, s + 3, s + 4)
            at = emit(OP_ADD, d, s + 2, s + 3)
        ek = E_CMP
        ea = d
        eb = 0
        eimm = 1
        et = TY_INT
        top = d + 1
        return 0
    if t == 42 or t == 47 or t == 37:
        name = "__mulll"
        if t == 47 and sgn == 1:
            name = "__divll"
        elif t == 47:
            name = "__udivll"
        elif t == 37 and sgn == 1:
            name = "__modll"
        elif t == 37:
            name = "__umodll"
        runtime_call(name, a, 2, b, 2)
        wide_result(d)
        et = rt
        return 0
    if top < d + 2:
        top = d + 2
    s = top
    top += 1
    if t == 43:
        cr = b
        if d == b:
            cr = a
        at = emit(OP_ADDU, d, a, b)
        at = emit(OP_SLT, s, d, cr)
        at = emit(OP_ADDU, d + 1, a + 1, b + 1)
        at = emit(OP_ADDU, d + 1, d + 1, s)
    elif t == 45:
        at = emit(OP_SLT, s, a, b)
        at = emit(OP_SUBU, d, a, b)
        at = emit(OP_SUBU, d + 1, a + 1, b + 1)
        at = emit(OP_SUBU, d + 1, d + 1, s)
    else:
        w = OP_ANDU
        if t == 124:
            w = OP_ORU
        elif t == 94:
            w = OP_XORU
        at = emit(w, d, a, b)
        at = emit(w, d + 1, a + 1, b + 1)
    ek = E_PAIR
    ev = d
    et = rt
    top = d + 2
    return 0


def wide_unary(t):
    """Unary - or ~ on a long long value."""
    global ek, ev, ea, top
    if ek == E_CONST:
        if t == 45:
            w_sub(0, 0, ev, ea)
            ev = wres_lo
            ea = wres_hi
        else:
            ev = TWO32 - 1 - ev
            ea = TWO32 - 1 - ea
        return 0
    r = wide_regs()
    free_desc()
    d = top
    top = d + 2
    if t == 45:
        s = top
        top += 1
        at = emit(OP_SNEI, s, r, 0)
        at = emit(OP_MULUI, d, r, -1)
        at = emit(OP_MULUI, d + 1, r + 1, -1)
        at = emit(OP_SUBU, d + 1, d + 1, s)
    else:
        at = emit(OP_XORUI, d, r, -1)
        at = emit(OP_XORUI, d + 1, r + 1, -1)
    ek = E_PAIR
    ev = d
    top = d + 2
    return 0


def wide_step(d, r, delta):
    """Registers d, d + 1 get the long long in r, r + 1 plus delta (1 or -1)."""
    global top
    c = top
    if delta == 1:
        at = emit(OP_ADDUI, d, r, 1)
        at = emit(OP_SEQI, c, d, 0)
        at = emit(OP_ADDU, d + 1, r + 1, c)
    else:
        at = emit(OP_SEQI, c, r, 0)
        at = emit(OP_ADDUI, d, r, -1)
        at = emit(OP_SUBU, d + 1, r + 1, c)


def wincrement(delta, postfix):
    """++/-- on a long long lvalue in the current descriptor."""
    global ek, ev, top
    if ek == E_LOCAL:
        r = ev
        if postfix == 1:
            k = top
            top += 2
            at = emit(OP_MV, k, r, 0)
            at = emit(OP_MV, k + 1, r + 1, 0)
            wide_step(r, r, delta)
            ek = E_PAIR
            ev = k
        else:
            wide_step(r, r, delta)
        return 0
    lk = ek
    lv = ev
    la = ea
    t = wide_regs()
    u = top
    top += 2
    wide_step(u, t, delta)
    if lk == E_GLOBAL:
        at = emit(OP_SWG, u, 0, lv)
        at = emit(OP_SWG, u + 1, 0, lv + 1)
    else:
        at = emit(OP_SW, u, lv, la)
        at = emit(OP_SW, u + 1, lv, la + 1)
    ek = E_PAIR
    if postfix == 1:
        top = u
        ev = t
    else:
        ev = u
    return 0


def place(d):
    """Put the current value in register d, or in d and d + 1 for a long long."""
    global ek, ev
    iw = is_wide(et)
    if iw == 1:
        r = wide_regs()
        if r != d:
            at = emit(OP_MV, d, r, 0)
            at = emit(OP_MV, d + 1, r + 1, 0)
        ek = E_PAIR
        ev = d
        return 0
    move_to(d)
    return 0


def arith_type(a, b):
    """Common type of the arithmetic types a and b (the usual arithmetic conversions)."""
    a = unq(a)
    b = unq(b)
    ka = ty_kind[a]
    kb = ty_kind[b]
    if ka == TK_DOUBLE or kb == TK_DOUBLE:
        if a == TY_LDOUBLE or b == TY_LDOUBLE:
            return TY_LDOUBLE
        if a == TY_DOUBLE or b == TY_DOUBLE:
            return TY_DOUBLE
        return TY_FLOAT
    if ka == TK_ULLONG or kb == TK_ULLONG:
        return TY_ULLONG
    if ka == TK_LLONG or kb == TK_LLONG:
        return TY_LLONG
    if a == TY_ULONG or b == TY_ULONG:
        return TY_ULONG
    if a == TY_LONG or b == TY_LONG:
        if ka == TK_UINT or kb == TK_UINT:
            return TY_ULONG
        return TY_LONG
    if ka == TK_UINT or kb == TK_UINT:
        return TY_UINT
    return TY_INT


def promoted(t):
    """t after the integer promotions; unsigned char and unsigned short become unsigned int."""
    t = unq(t)
    k = ty_kind[t]
    if k == TK_CHAR or k == TK_BOOL:
        return TY_INT
    if k == TK_INT and t != TY_LONG:
        return TY_INT
    if k == TK_UINT and t != TY_ULONG:
        return TY_UINT
    return t


def check_compare(t, lk, lv, a, b):
    """Constraints of comparison operator t between the left operand (lk, lv) of type a and the current value of
    type b."""
    pa = 0
    if ty_kind[a] == TK_PTR:
        pa = 1
    pb = 0
    if ty_kind[b] == TK_PTR:
        pb = 1
    if pa == 0 and pb == 0:
        return 0
    eq = 0
    if t == T_EQ or t == T_NE:
        eq = 1
    if pa == 1 and pb == 1:
        ua = unq(ty_base[a])
        ub = unq(ty_base[b])
        if eq == 1 and (ty_kind[ua] == TK_VOID or ty_kind[ub] == TK_VOID):
            return 0
        same = same_type(ua, ub)
        if same == 0:
            error("comparison of distinct pointer types")
        return 0
    n = 0
    if eq == 1 and pa == 1:
        n = null_constant(b, ek, ev)
    elif eq == 1:
        n = null_constant(a, lk, lv)
    if n == 0:
        error("comparison between pointer and integer")
    return 0


def binary_op(t, lk, lv, lt, lh):
    """Combine the left operand (lk, lv, and lh for a long long constant) of type lt with the current
    descriptor using operator t."""
    global ek, ev, ea, eb, eimm, et, top
    x = rvalue()
    olt = lt
    ot = et
    ra = is_record(lt)
    rb = is_record(et)
    if ra == 1 or rb == 1:
        error("invalid operands to binary operator")
    if op_kind[t + 1] == O_CMP:
        x = check_compare(t, lk, lv, olt, ot)
    elif t == 45 and ty_kind[olt] == TK_PTR and ty_kind[ot] == TK_PTR:
        ua = unq(ty_base[olt])
        ub = unq(ty_base[ot])
        same = same_type(ua, ub)
        if same == 0:
            error("subtraction of pointers to incompatible types")
    wa = is_wide(lt)
    wb = is_wide(et)
    if wa == 1 or wb == 1:
        if (t == T_SHL or t == T_SHR) and wa == 0:
            x = convert(TY_INT)
        elif ty_kind[lt] == TK_PTR or ty_kind[et] == TK_PTR:
            if wb == 1:
                x = convert(TY_INT)
            else:
                convert_left(lk, lv, lh, lt, TY_INT)
                lk = conv_k
                lv = conv_v
                lt = TY_INT
        elif ty_kind[lt] == TK_DOUBLE or ty_kind[et] == TK_DOUBLE:
            if wb == 1:
                x = convert(TY_DOUBLE)
            else:
                convert_left(lk, lv, lh, lt, TY_DOUBLE)
                lk = conv_k
                lv = conv_v
                lt = TY_DOUBLE
        else:
            wide_binary(t, lk, lv, lh, lt)
            return 0
    kind = op_kind[t + 1]
    fa_ = is_arith(lt)
    fb_ = is_arith(et)
    dbl = 0
    if fa_ == 1 and fb_ == 1 and (ty_kind[lt] == TK_DOUBLE or ty_kind[et] == TK_DOUBLE):
        dbl = 1
        if kind != O_CMP:
            if kind != O_ARITH or (t != 43 and t != 45 and t != 42 and t != 47):
                error("invalid operands to binary operator")
            x = convert(TY_DOUBLE)
            x = farith(t, lk, lv)
            et = arith_type(olt, ot)
            return 0
    uns = 0
    li = is_integer(lt)
    ri = is_integer(et)
    if li == 1 and ri == 1 and dbl == 0:
        if ty_kind[lt] == TK_UINT:
            uns = 1
        elif ty_kind[et] == TK_UINT and t != T_SHL and t != T_SHR:
            uns = 1
        if uns == 1 and t != T_SHL and t != T_SHR:
            x = convert(TY_UINT)
            if ty_kind[lt] != TK_UINT:
                if lk == E_CONST:
                    v = to_u(lv)
                    lv = v
                else:
                    d = top
                    top += 1
                    at = emit(OP_ADDUI, d, lv, 0)
                    lk = E_TEMP
                    lv = d
    if kind == O_CMP:
        c = op_reg[t + 1]
        if lk == E_CONST and ek == E_CONST:
            ev = compare_const(c, lv, ev)
            et = TY_INT
            return 0
        if lk == E_CONST:
            r = to_reg()
            if c == C_LT:
                c = C_GT
            elif c == C_GT:
                c = C_LT
            elif c == C_LE:
                c = C_GE
            elif c == C_GE:
                c = C_LE
            ek = E_CMP
            ev = c
            ea = r
            eb = lv
            eimm = 1
            et = TY_INT
            return 0
        if ek == E_CONST:
            b = ev
            ek = E_CMP
            ev = c
            ea = lv
            eb = b
            eimm = 1
            et = TY_INT
            return 0
        r = to_reg()
        ek = E_CMP
        ev = c
        ea = lv
        eb = r
        eimm = 0
        et = TY_INT
        return 0
    lp = 0
    if ty_kind[lt] == TK_PTR:
        lp = 1
    rp = 0
    if ty_kind[et] == TK_PTR:
        rp = 1
    rt = et
    if lp == 1 and rp == 1:
        if t != 45:
            error("invalid operands to binary operator")
        s = ty_size[ty_base[lt]]
        x = arith(45, lk, lv, 0)
        if s != 1:
            r = to_reg()
            free_desc()
            d = top
            top += 1
            at = emit(OP_DIVI, d, r, s)
            ek = E_TEMP
            ev = d
        et = TY_INT
        return 0
    if lp == 1:
        if t != 43 and t != 45:
            error("invalid operands to binary operator")
        x = scale(ty_size[ty_base[lt]])
        x = arith(t, lk, lv, 0)
        et = lt
        return 0
    if rp == 1:
        if t != 43:
            error("invalid operands to binary operator")
        # integer + pointer: scale the integer and add
        pr = to_reg()
        ek = lk
        ev = lv
        et = TY_INT
        x = scale(ty_size[ty_base[rt]])
        x = arith(43, E_TEMP, pr, 0)
        et = rt
        return 0
    x = arith(t, lk, lv, uns)
    if t == T_SHL or t == T_SHR:
        et = promoted(olt)
    else:
        et = arith_type(olt, ot)
    return 0


def logical(t, prec):
    """Left operand of && or || is the current descriptor."""
    global ek, ev, et, top, nfixup
    sense = 0
    if t == T_OROR:
        sense = 1
    x = rvalue()
    iw = is_wide(et)
    if iw == 1:
        x = convert(TY_BOOL)
    if ek == E_CONST:
        lv = ev
        code_len = length(op)
        saved_top = top
        saved_fixup = nfixup
        x = binary(prec + 1)
        x = rvalue()
        iw = is_wide(et)
        if iw == 1:
            x = convert(TY_BOOL)
        decided = 0
        if (sense == 0 and lv == 0) or (sense == 1 and lv != 0):
            decided = 1
        if decided == 1 or ek == E_CONST:
            v = sense
            if decided == 0:
                v = 0
                if ev != 0:
                    v = 1
            truncate_code(code_len)
            top = saved_top
            nfixup = saved_fixup
            ek = E_CONST
            ev = v
            et = TY_INT
            return 0
        j1 = 0
    else:
        j1 = jump_if(sense)
        x = binary(prec + 1)
    j2 = jump_if(sense)
    d = top
    top += 1
    at = emit(OP_LI, d, 0, 1 - sense)
    j3 = emit(OP_J, 0, 0, 0)
    patch(j1, length(op) + 1)
    patch(j2, length(op) + 1)
    at = emit(OP_LI, d, 0, sense)
    patch(j3, length(op) + 1)
    ek = E_TEMP
    ev = d
    et = TY_INT


def binary(min_prec):
    global ek, ev, top, asg_result
    x = unary()
    while True:
        prec = 0
        if tok < TOKEN_LIMIT:
            prec = op_prec[tok + 1]
        if prec == 0 or prec < min_prec:
            break
        t = tok
        next_token()
        if op_kind[t + 1] == O_LOGIC:
            logical(t, prec)
            continue
        x = rvalue()
        lh = 0
        iw = is_wide(et)
        if asg_result == 1 and ek == E_LOCAL:
            n = top
            if iw == 1:
                top += 2
                at = emit(OP_MV, n, ev, 0)
                at = emit(OP_MV, n + 1, ev + 1, 0)
                ek = E_PAIR
            else:
                top += 1
                at = emit(OP_MV, n, ev, 0)
                ek = E_TEMP
            ev = n
        asg_result = 0
        if iw == 1:
            if ek == E_CONST:
                lh = ea
            elif ek != E_LOCAL and ek != E_PAIR:
                r = wide_regs()
        elif ek != E_CONST and ek != E_LOCAL and ek != E_REG:
            r = to_reg()
        lk = ek
        lv = ev
        lt = et
        x = binary(prec + 1)
        x = binary_op(t, lk, lv, lt, lh)
    return 0


def call():
    """tok is '('; calls the function designated by the current descriptor."""
    global top
    s = 0
    rt = 0
    fty = 0
    if ek == E_FUNC:
        s = ev
        fty = et
        if ty_kind[fty] == TK_PTR:
            fty = ty_base[fty]
    else:
        x = rvalue()
        if ty_kind[et] != TK_PTR or ty_kind[ty_base[et]] != TK_FUNC:
            error("called object is not a function or function pointer")
        fty = ty_base[et]
        rt = to_reg()
    if ty_len[fty] >= VARIADIC:
        variadic_call(s, rt, fty)
        return 0
    ret = ty_base[fty]
    space = -1
    off = 0
    rr = is_multi(ret)
    if rr == 1:
        space = top
        top += ty_size[ret]
        off = 1
    base = top
    nargs = 0
    pool = ty_params[fty]
    next_token()
    if tok != 41:
        while True:
            top = base + 2 + off
            x = assign_expr()
            if pool > 0 and nargs < ty_len[fty]:
                x = convert_arg(fparam[pool + nargs])
            off = put_arg(base + 2 + off, off)
            nargs += 1
            if tok != 44:
                break
            next_token()
    expect(41, "')'")
    if ty_len[fty] > 0 and nargs != ty_len[fty]:
        error("wrong number of arguments")
    if rr == 1:
        at = emit(OP_LEA, base + 2, 0, space)
    emit_call(s, rt, base, fty, space)


def convert_arg(t):
    """Convert an argument to its parameter type t."""
    ra = is_record(t)
    rb = is_record(et)
    if ra == 1 or rb == 1:
        u = unq(t)
        if u != et:
            error("incompatible type for argument")
        return 0
    x = check_assign(t)
    x = convert(t)


def put_arg(r, off):
    """Put the current value at register r; returns off plus the words it takes."""
    global top
    ir = is_record(et)
    if ir == 1:
        n = ty_size[et]
        if top < r + n:
            top = r + n
        copy_record(E_LOCAL, r, 0)
        return off + n
    iw = is_wide(et)
    place(r)
    return off + 1 + iw


def variadic_call(s, rt, fty):
    """Arguments go to consecutive registers; the fixed ones are copied above them, and the address of the
    rest is passed as the hidden argument."""
    global top
    nfixed = ty_len[fty] - VARIADIC
    pool = ty_params[fty]
    ret = ty_base[fty]
    rr = is_multi(ret)
    space = -1
    off0 = 0
    if rr == 1:
        space = top
        top += ty_size[ret]
        off0 = 1
    first = top
    nargs = 0
    off = 0
    next_token()
    if tok != 41:
        while True:
            top = first + off
            x = assign_expr()
            if pool > 0 and nargs < nfixed:
                ir = is_record(fparam[pool + nargs])
                if ir == 1:
                    error("struct or union parameters of variadic functions are not supported")
                x = convert(fparam[pool + nargs])
            off = put_arg(first + off, off)
            nargs += 1
            if tok != 44:
                break
            next_token()
    expect(41, "')'")
    if nargs < nfixed:
        error("too few arguments")
    base = first + off
    nwords = 0
    i = 0
    while i < nfixed:
        nwords += ty_size[fparam[pool + i]]
        i += 1
    i = 0
    while i < nwords:
        at = emit(OP_MV, base + 2 + off0 + i, first + i, 0)
        i += 1
    at = emit(OP_LEA, base + 2 + off0 + nwords, 0, first + nwords)
    if rr == 1:
        at = emit(OP_LEA, base + 2, 0, space)
    emit_call(s, rt, base, fty, space)


def emit_call(s, rt, base, fty, space):
    """space: where a struct or union result goes, -1 for other results."""
    global ek, ev, et, top, nfixup
    if s != 0:
        if global_kind[s] == G_SYSCALL:
            at = emit(OP_SYS, base, 0, global_value[s])
        else:
            at = emit(OP_CALL, base, 0, global_value[s])
            if global_value[s] == 0:
                nfixup += 1
                fixup_at[nfixup] = at
                fixup_sym[nfixup] = s
    else:
        at = emit(OP_CALLR, base, rt, 0)
    top = base + 3
    ret = ty_base[fty]
    et = ret
    if ty_kind[ret] == TK_VOID:
        ek = E_VOID
    elif space >= 0:
        ek = E_LOCAL
        iw = is_wide(ret)
        if iw == 1:
            ek = E_PAIR
        ev = space
        top = space + ty_size[ret]
    else:
        ek = E_TEMP
        ev = base + 2


def index_first():
    """i[p] with the integer i in the current descriptor: *(i + p)."""
    global ek, ev, ea, et, top
    lh = 0
    iw = is_wide(et)
    if iw == 1:
        x = convert(TY_INT)
    if ek != E_CONST and ek != E_LOCAL and ek != E_REG:
        r = to_reg()
    lk = ek
    lv = ev
    lt = et
    next_token()
    x = expression()
    expect(93, "']'")
    x = rvalue()
    if ty_kind[et] != TK_PTR:
        error("subscripted value is neither array nor pointer")
    x = binary_op(43, lk, lv, lt, lh)
    pointee = ty_base[et]
    r = to_reg()
    ek = E_DEREF
    ev = r
    ea = 0
    et = pointee
    return 0


def subscript():
    """tok is '['; indexes the current pointer or array."""
    global ek, ev, ea, et, top
    x = rvalue()
    ii = is_integer(et)
    if ty_kind[et] != TK_PTR and ii == 1:
        x = index_first()
        return 0
    if ty_kind[et] != TK_PTR:
        error("subscripted value is neither array nor pointer")
    elem = ty_base[et]
    s = ty_size[elem]
    if ek != E_CONST and ek != E_FRAME and ek != E_LOCAL and ek != E_REG:
        r = to_reg()
    lk = ek
    lv = ev
    next_token()
    x = expression()
    expect(93, "']'")
    x = rvalue()
    iw = is_wide(et)
    if iw == 1:
        x = convert(TY_INT)
    ii = is_integer(et)
    if ii == 0:
        error("array subscript is not an integer")
    if ek == E_CONST:
        off = ev * s
        if lk == E_CONST:
            ek = E_GLOBAL
            ev = lv + off
        elif lk == E_FRAME:
            ek = E_LOCAL
            ev = lv + off
        else:
            ek = E_DEREF
            ev = lv
            ea = off
        et = elem
        return 0
    x = scale(s)
    ri = to_reg()
    if lk == E_CONST:
        if ri >= nactive:
            top = ri
        d = top
        top += 1
        at = emit(OP_ADDI, d, ri, lv)
    elif lk == E_FRAME:
        t = top
        top += 1
        at = emit(OP_LEA, t, 0, lv)
        if ri >= nactive:
            top = ri
        else:
            top = t
        d = top
        top += 1
        at = emit(OP_ADD, d, t, ri)
    else:
        if ri >= nactive:
            top = ri
        if lv >= nactive and lv < top:
            top = lv
        d = top
        top += 1
        at = emit(OP_ADD, d, lv, ri)
    ek = E_DEREF
    ev = d
    ea = 0
    et = elem
    return 0


def string_literal():
    """tok is a string literal; joins adjacent literals and makes the descriptor the char array."""
    global ek, ev, et, data_end
    addr = tval
    n = tstrlen
    st = tstrtype
    next_token()
    while tok == T_STR:
        # the next literal was stored right after this one: drop the terminator in between
        i = tval
        while i < tval + tstrlen:
            mem[i - 1] = mem[i]
            i += 1
        mem[data_end] = 0
        data_end -= 1
        n += tstrlen - 1
        if st == TY_CHAR:
            st = tstrtype
        next_token()
    ek = E_CONST
    ev = addr
    t = array_of(st, n)
    et = t


def primary():
    global ek, ev, ea, et, top, asg_result, reg_lval
    asg_result = 0
    reg_lval = 0
    if tok == T_NUM:
        ek = E_CONST
        ev = tval
        et = TY_INT
        if tunsigned == 1:
            et = TY_UINT
        elif tunsigned == 2:
            et = TY_LONG
        elif tunsigned == 3:
            et = TY_ULONG
        elif tunsigned == 4:
            et = TY_USHORT
        if tfloat == 1:
            et = TY_DOUBLE
        elif tfloat == 2:
            et = TY_FLOAT
        elif tfloat == 3:
            et = TY_LDOUBLE
        if twide == 1:
            et = TY_LLONG
            if tunsigned == 1 or tunsigned == 3:
                et = TY_ULLONG
            ea = thi
        if pp_mode == 1 and tfloat == 0:
            x = pp_widen()
        next_token()
        return 0
    if tok == T_STR:
        string_literal()
        return 0
    if tok == 40:
        next_token()
        sd = starts_decl()
        if sd == 1:
            t = type_name()
            expect(41, "')'")
            if tok == 123:
                compound_literal(t)
                return 0
            x = unary()
            x = rvalue()
            sc = is_scalar(t)
            if ty_kind[t] == TK_VOID:
                ek = E_VOID
            elif sc == 0:
                error("cast to a non-scalar type")
            else:
                x = convert(t)
            et = unq(t)
            return 0
        x = expression()
        expect(41, "')'")
        return 0
    if tok == T_ID:
        name = tval
        next_token()
        if strlen(name) == 18:
            bo = same_word(name, "__builtin_offsetof")
            if bo == 1:
                builtin_offsetof()
                return 0
        if strlen(name) == 8 and tok == 40:
            ge = same_word(name, "_Generic")
            if ge == 1:
                generic_selection()
                return 0
        s = find_local(name)
        if s > 0:
            k = local_kind[s]
            if k == L_VAR:
                ek = E_LOCAL
                ev = local_reg[s]
                et = local_type[s]
                reg_lval = local_regq[s]
                return 0
            if k == L_CONST:
                ek = E_CONST
                ev = local_reg[s]
                et = TY_INT
                return 0
            if k == L_TYPEDEF:
                error(concat("unexpected type name ", name))
            s = local_reg[s]
        else:
            s = find_global(name)
            if s > 0 and global_kind[s] == G_LAZY:
                declare_lazy(s)
        if s == 0 and tok == 40:
            v = lib_lookup(name)
            if v < 0:
                error(concat(concat("implicit declaration of library function ", name), "; include its header"))
            error(concat("implicit declaration of function ", name))
        if s == 0:
            error(concat("undeclared identifier ", name))
        et = global_type[s]
        k = global_kind[s]
        if k == G_VAR:
            ek = E_GLOBAL
            ev = global_value[s]
        elif k == G_EXTARR:
            r = top
            top += 1
            at = emit(OP_LWG, r, 0, global_value[s])
            if global_init[s] % 2 == 0:
                global_init[s] += 1
            ek = E_DEREF
            ev = r
            ea = 0
        elif k == G_CONST:
            ek = E_CONST
            ev = global_value[s]
        elif k == G_TYPEDEF:
            error(concat("unexpected type name ", name))
        else:
            ek = E_FUNC
            ev = s
        return 0
    error("expected an expression")


def drop_data(d):
    """Free the data after mem[d], which unevaluated code allocated."""
    global data_end
    while data_end > d:
        mem[data_end] = 0
        data_end -= 1


def generic_selection():
    """tok is '(' after _Generic."""
    global ek, ev, ea, eb, eimm, et, top, nfixup
    d0 = data_end
    expect(40, "'('")
    code_len = length(op)
    t0 = top
    f0 = nfixup
    x = assign_expr()
    x = rvalue()
    ct = et
    truncate_code(code_len)
    top = t0
    nfixup = f0
    drop_data(d0)
    state = 0
    dstart = 0
    dend = 0
    sk = 0
    sv = 0
    sa = 0
    sb = 0
    si = 0
    st = 0
    stop = 0
    while tok == 44:
        next_token()
        isdef = 0
        at = 0
        if tok == K_DEFAULT:
            isdef = 1
            next_token()
        else:
            at = type_name()
        bd = data_end
        expect(58, "':'")
        before = length(op)
        bt = top
        bf = nfixup
        x = assign_expr()
        take = 0
        if isdef == 1 and state == 0:
            take = 1
        elif isdef == 0 and state != 2:
            same = same_type(at, ct)
            if same == 1:
                take = 1
        if take == 1:
            if state == 1 and dend > dstart:
                op[dstart + 1] = OP_J
                fa[dstart + 1] = 0
                fb[dstart + 1] = 0
                fc[dstart + 1] = dend + 1
            state = 2
            if isdef == 1:
                state = 1
                dstart = before
                dend = length(op)
            sk = ek
            sv = ev
            sa = ea
            sb = eb
            si = eimm
            st = et
            stop = top
        else:
            truncate_code(before)
            top = bt
            nfixup = bf
            drop_data(bd)
    expect(41, "')'")
    if state == 0:
        error("_Generic selector is not compatible with any association")
    ek = sk
    ev = sv
    ea = sa
    eb = sb
    eimm = si
    et = st
    top = stop


def builtin_offsetof():
    """tok is '(' after __builtin_offsetof: (type, member.member...)."""
    global ek, ev, et
    expect(40, "'('")
    t = type_name()
    expect(44, "','")
    off = 0
    while True:
        ir = is_record(t)
        if ir == 0 or ty_len[t] < 0:
            error("offsetof needs a complete struct or union")
        if tok != T_ID:
            error("expected a member name")
        m = member_index(t, tval)
        while m == 0:
            j = anon_member(t, tval)
            if j == 0:
                error(concat("no member named ", tval))
            off += memb_off[j]
            t = memb_type[j]
            m = member_index(t, tval)
        if memb_bits[m] > 0:
            error("offsetof of a bit-field")
        off += memb_off[m]
        t = memb_type[m]
        next_token()
        while tok == 91:
            if ty_kind[t] != TK_ARRAY:
                error("subscripted value is not an array")
            next_token()
            v = constant_expression()
            expect(93, "']'")
            t = ty_base[t]
            off += v * ty_size[t]
        if tok != 46:
            break
        next_token()
    expect(41, "')'")
    ek = E_CONST
    ev = off
    et = TY_UINT


def fincrement(delta, postfix):
    """++/-- on a floating lvalue in the current descriptor."""
    global ek, ev, top
    lk = ek
    lv = ev
    la = ea
    t = load_lvalue(lk, lv, la)
    c = top
    top += 1
    at = emit(OP_LI, c, 0, delta)
    u = top
    top += 1
    at = emit(F_OPS[43], u, t, c)
    if lk == E_LOCAL:
        if postfix == 1:
            k = top
            top += 1
            at = emit(OP_MV, k, t, 0)
            t = k
        at = emit(OP_MV, lv, u, 0)
    elif lk == E_GLOBAL:
        at = emit(OP_SWG, u, 0, lv)
    else:
        at = emit(OP_SW, u, lv, la)
    ek = E_TEMP
    ev = u
    if postfix == 1:
        ev = t


def increment(delta, postfix):
    """++/-- on the lvalue in the current descriptor."""
    global ek, ev, et, top, asg_result
    check_lvalue()
    if ty_kind[et] == TK_DOUBLE:
        fincrement(delta, postfix)
        return 0
    iw = is_wide(et)
    if iw == 1:
        x = wincrement(delta, postfix)
        return 0
    if ek == E_BITF:
        lk = eb
        lv = ev
        la = ea
        bits = eimm
        old = bitf_value(lk, lv, la, bits, 1)
        n = top
        top += 1
        add = OP_ADDI
        if ty_kind[et] == TK_UINT:
            add = OP_ADDUI
        at = emit(add, n, old, delta)
        if ty_kind[et] == TK_BOOL:
            at = emit(OP_SNEI, n, n, 0)
        f = bitf_store(lk, lv, la, bits, n)
        ek = E_TEMP
        ev = f
        if postfix == 1:
            ev = old
        return 0
    step = delta
    if ty_kind[et] == TK_PTR:
        step = delta * ty_size[ty_base[et]]
    add = OP_ADDI
    if ty_kind[et] == TK_UINT:
        add = OP_ADDUI
    if ek == E_LOCAL:
        if postfix == 1:
            t = top
            top += 1
            at = emit(OP_MV, t, ev, 0)
            at = emit(add, ev, ev, step)
            if ty_kind[et] == TK_BOOL:
                at = emit(OP_SNEI, ev, ev, 0)
            ek = E_TEMP
            ev = t
        else:
            at = emit(add, ev, ev, step)
            if ty_kind[et] == TK_BOOL:
                at = emit(OP_SNEI, ev, ev, 0)
            asg_result = 1
        return 0
    lk = ek
    lv = ev
    la = ea
    t = load_lvalue(lk, lv, la)
    u = top
    top += 1
    at = emit(add, u, t, step)
    if ty_kind[et] == TK_BOOL:
        at = emit(OP_SNEI, u, u, 0)
    if lk == E_GLOBAL:
        at = emit(OP_SWG, u, 0, lv)
    else:
        at = emit(OP_SW, u, lv, la)
    ek = E_TEMP
    if postfix == 1:
        top = u
        ev = t
    else:
        ev = u
    return 0


def postfix():
    global reg_lval
    x = primary()
    while True:
        if tok == 91:
            reg_lval = 0
            x = subscript()
        elif tok == 40:
            reg_lval = 0
            call()
        elif tok == 46:
            member(0)
        elif tok == T_ARROW:
            reg_lval = 0
            member(1)
        elif tok == T_INC or tok == T_DEC:
            reg_lval = 0
            delta = 1
            if tok == T_DEC:
                delta = -1
            next_token()
            x = increment(delta, 1)
        else:
            break
    return 0


def member(arrow):
    """tok is '.' or '->'."""
    global ek, ev, ea, eb, eimm, et
    if arrow == 1:
        x = rvalue()
        if ty_kind[et] != TK_PTR:
            error("'->' on a value that is not a pointer")
        st = ty_base[et]
        r = to_reg()
        ek = E_DEREF
        ev = r
        ea = 0
        et = st
    ir = is_record(et)
    if ir == 0:
        error("member access on a value that is not a struct or union")
    if ty_len[et] < 0:
        error("member access on an incomplete struct or union")
    next_token()
    if tok != T_ID:
        error("expected a member name")
    if ek != E_LOCAL and ek != E_GLOBAL and ek != E_DEREF:
        error("member access on a struct or union that is not an lvalue")
    name = tval
    sq = ty_qual[et]
    m = member_index(et, name)
    while m == 0:
        j = anon_member(et, name)
        if j == 0:
            error(concat("no member named ", name))
        if ek == E_DEREF:
            ea += memb_off[j]
        else:
            ev += memb_off[j]
        et = memb_type[j]
        m = member_index(et, name)
    next_token()
    if ek == E_DEREF:
        ea += memb_off[m]
    else:
        ev += memb_off[m]
    et = memb_type[m]
    if memb_bits[m] > 0:
        eb = ek
        ek = E_BITF
        eimm = bitf_code(m)
        et = bitf_type(m)
        sq = qual_or(sq, ty_qual[memb_type[m]])
    if sq != 0:
        et = qualified(et, sq)


def sizeof_expr():
    """tok is sizeof; the operand's code is emitted and then removed."""
    global ek, ev, et, top, nfixup
    d0 = data_end
    next_token()
    code_len = length(op)
    saved_top = top
    saved_fixup = nfixup
    t = 0
    if tok == 40:
        next_token()
        sd = starts_decl()
        if sd == 1:
            t = type_name()
            expect(41, "')'")
        else:
            x = expression()
            if ek == E_BITF:
                error("sizeof applied to a bit-field")
            expect(41, "')'")
            t = et
    else:
        x = unary()
        if ek == E_BITF:
            error("sizeof applied to a bit-field")
        t = et
    truncate_code(code_len)
    top = saved_top
    nfixup = saved_fixup
    drop_data(d0)
    c = is_complete(t)
    if c == 0:
        error("invalid application of sizeof")
    ek = E_CONST
    ev = ty_size[t]
    et = TY_UINT


def unary():
    global ek, ev, ea, et, top
    t = tok
    if t == K_SIZEOF:
        sizeof_expr()
        return 0
    if t == K_ALIGNOF:
        next_token()
        expect(40, "'('")
        at = type_name()
        expect(41, "')'")
        ek = E_CONST
        ev = 1
        et = TY_UINT
        return 0
    if t == 38:
        next_token()
        x = unary()
        if reg_lval == 1 and ek == E_LOCAL:
            error("address of a register variable requested")
        if ek == E_BITF:
            error("cannot take the address of a bit-field")
        if ek == E_FUNC:
            p = pointer_to(et)
            et = p
            return 0
        if ek != E_LOCAL and ek != E_GLOBAL and ek != E_DEREF:
            error("lvalue required as unary '&' operand")
        if ek == E_LOCAL:
            ek = E_FRAME
        elif ek == E_GLOBAL:
            ek = E_CONST
        elif ea == 0:
            if ev >= nactive:
                ek = E_TEMP
            else:
                ek = E_REG
        else:
            b = ev
            if b >= nactive:
                top = b
            d = top
            top += 1
            at = emit(OP_ADDI, d, b, ea)
            ek = E_TEMP
            ev = d
        p = pointer_to(et)
        et = p
        return 0
    if t == 42:
        next_token()
        x = unary()
        x = rvalue()
        if ty_kind[et] != TK_PTR:
            error("invalid type argument of unary '*'")
        pointee = ty_base[et]
        r = to_reg()
        ek = E_DEREF
        ev = r
        ea = 0
        et = pointee
        return 0
    if t == 45 or t == 33 or t == 126 or t == 43:
        next_token()
        x = unary()
        x = rvalue()
        sc = is_scalar(et)
        if t != 33 and sc == 0:
            error("invalid operand to unary operator")
        if t != 33 and ty_kind[et] == TK_PTR:
            error("invalid operand to unary operator")
        if t == 43:
            if ty_kind[et] != TK_DOUBLE and ty_kind[et] != TK_PTR:
                et = promoted(et)
            return 0
        if t != 33 and ty_kind[et] == TK_PTR:
            error("invalid operand to unary operator")
        if t != 33 and ty_kind[et] == TK_DOUBLE:
            if t == 126:
                error("invalid operand to unary '~'")
            if ek == E_CONST:
                v = fmul(ev, -1)
                ev = v
                return 0
            r = to_reg()
            m = top
            top += 1
            at = emit(OP_LI, m, 0, -1)
            free_desc()
            d = top
            top += 1
            at = emit(F_OPS[42], d, r, m)
            ek = E_TEMP
            ev = d
            return 0
        iw = is_wide(et)
        if iw == 1 and t == 33:
            x = convert(TY_BOOL)
        elif iw == 1:
            x = wide_unary(t)
            return 0
        uns = 0
        if t != 33 and ty_kind[et] == TK_UINT:
            uns = 1
        pt = promoted(et)
        et = TY_INT
        if t != 33:
            et = pt
        if ek == E_CONST:
            if t == 45:
                ev = 0 - ev
            elif t == 126:
                ev = 0 - ev - 1
            elif ev == 0:
                ev = 1
            else:
                ev = 0
            if uns == 1:
                v = to_u(ev)
                ev = v
            return 0
        if t == 33 and ek == E_CMP:
            if ev < 2:
                ev = 1 - ev
            else:
                ev = 7 - ev
            return 0
        r = to_reg()
        free_desc()
        d = top
        top += 1
        if t == 45 and uns == 1:
            at = emit(OP_MULUI, d, r, -1)
        elif t == 45:
            at = emit(OP_MULI, d, r, -1)
        elif t == 126 and uns == 1:
            at = emit(OP_XORUI, d, r, -1)
        elif t == 126:
            at = emit(OP_XORI, d, r, -1)
        else:
            at = emit(OP_SEQI, d, r, 0)
        ek = E_TEMP
        ev = d
        return 0
    if t == T_INC or t == T_DEC:
        next_token()
        x = unary()
        delta = 1
        if t == T_DEC:
            delta = -1
        x = increment(delta, 0)
        return 0
    x = postfix()
    return 0


def conditional():
    global ek, ev, ea, et, top
    x = binary(1)
    if tok != 63:
        return 0
    next_token()
    x = rvalue()
    iw = is_wide(et)
    if iw == 1:
        x = convert(TY_BOOL)
    cc = 0
    cv = 0
    if ek == E_CONST:
        cc = 1
        cv = ev
    code_len = length(op)
    j = jump_if(0)
    d = top
    top = d + 2
    a1 = length(op)
    x = expression()
    x = rvalue()
    pure1 = 0
    if length(op) == a1:
        pure1 = 1
    rt = et
    k1 = ek
    v1 = ev
    h1 = ea
    if ek == E_VOID or ty_kind[rt] == TK_VOID:
        top = d
        k = emit(OP_J, 0, 0, 0)
        patch(j, length(op) + 1)
        expect(58, "':'")
        x = conditional()
        patch(k, length(op) + 1)
        top = d
        ek = E_VOID
        et = TY_VOID
        return 0
    rec = is_record(rt)
    if rec == 1:
        if top < d + ty_size[rt]:
            top = d + ty_size[rt]
        copy_record(E_LOCAL, d, 0)
        top = d + ty_size[rt]
        k = emit(OP_J, 0, 0, 0)
        patch(j, length(op) + 1)
        expect(58, "':'")
        x = conditional()
        x = rvalue()
        u = unq(rt)
        if et != u:
            error("type mismatch in conditional expression")
        copy_record(E_LOCAL, d, 0)
        patch(k, length(op) + 1)
        ek = E_LOCAL
        ev = d
        et = rt
        top = d + ty_size[rt]
        return 0
    x = place(d)
    top = d + 2
    k = emit(OP_J, 0, 0, 0)
    patch(j, length(op) + 1)
    expect(58, "':'")
    a2 = length(op)
    x = conditional()
    x = rvalue()
    fold = 0
    if cc == 1 and cv != 0 and k1 == E_CONST and pure1 == 1:
        fold = 1
    if cc == 1 and cv == 0 and ek == E_CONST and length(op) == a2:
        fold = 1
    st = et
    k2 = ek
    v2 = ev
    h2 = ea
    wa = is_wide(rt)
    wb = is_wide(st)
    if wa == 1 or wb == 1:
        ct = rt
        fa_ = is_arith(rt)
        fb_ = is_arith(st)
        if fa_ == 1 and fb_ == 1:
            ct = arith_type(rt, st)
        wc = is_wide(ct)
        if fold == 1:
            truncate_code(code_len)
            top = d
            ek = E_CONST
            ev = v2
            ea = h2
            et = st
            if cv != 0:
                ev = v1
                ea = h1
                et = rt
            x = convert(ct)
            return 0
        x = convert(ct)
        x = place(d)
        if (wc == 1 and wa == 0) or (wa == 1 and ty_kind[ct] == TK_DOUBLE):
            k2j = emit(OP_J, 0, 0, 0)
            patch(k, length(op) + 1)
            top = d + 2
            ek = E_TEMP
            if wa == 1:
                ek = E_PAIR
            ev = d
            et = rt
            x = convert(ct)
            x = place(d)
            k = k2j
        patch(k, length(op) + 1)
        ek = E_TEMP
        top = d + 1
        if wc == 1:
            ek = E_PAIR
            top = d + 2
        ev = d
        et = ct
        return 0
    move_to(d)
    top = d + 1
    patch(k, length(op) + 1)
    ct = cond_type(rt, k1, v1, st, k2, v2)
    uns = 0
    if ty_kind[ct] == TK_UINT and (ty_kind[rt] != TK_UINT or ty_kind[st] != TK_UINT):
        uns = 1
    if fold == 1:
        truncate_code(code_len)
        top = d
        ek = E_CONST
        ev = v2
        if cv != 0:
            ev = v1
        et = ct
        if uns == 1:
            v = to_u(ev)
            ev = v
        return 0
    if uns == 1:
        at = emit(OP_ADDUI, d, d, 0)
    ek = E_TEMP
    ev = d
    et = ct


def cond_type(a, ka, va, b, kb, vb):
    """Type of c ? x : y for operands of types a and b; (ka, va), (kb, vb) tell null pointer constants."""
    fa = is_arith(a)
    fb = is_arith(b)
    if fa == 1 and fb == 1:
        t = arith_type(a, b)
        return t
    na = null_constant(a, ka, va)
    nb = null_constant(b, kb, vb)
    if ty_kind[a] == TK_PTR and ty_kind[b] == TK_PTR:
        if na == 1:
            return b
        if nb == 1:
            return a
        ba = ty_base[a]
        bb = ty_base[b]
        q = qual_or(ty_qual[ba], ty_qual[bb])
        ua = unq(ba)
        ub = unq(bb)
        r = ua
        if ty_kind[ub] == TK_VOID:
            r = ub
        elif ty_kind[ua] != TK_VOID:
            same = same_type(ua, ub)
            if same == 0:
                error("pointer type mismatch in conditional expression")
        r = qualified(r, q)
        t = pointer_to(r)
        return t
    if ty_kind[a] == TK_PTR and nb == 1:
        return a
    if ty_kind[b] == TK_PTR and na == 1:
        return b
    if ty_kind[a] == TK_PTR or ty_kind[b] == TK_PTR:
        error("pointer/integer type mismatch in conditional expression")
    return a


def null_constant(t, k, v):
    """1 if an operand of type t, kind k and value v is a null pointer constant."""
    if k != E_CONST or v != 0:
        return 0
    ii = is_integer(t)
    if ii == 1:
        return 1
    if ty_kind[t] == TK_PTR and ty_kind[ty_base[t]] == TK_VOID and ty_qual[ty_base[t]] == 0:
        return 1
    return 0


def check_assign(t):
    """The constraints of simple assignment (also initialization, arguments and return) of the current value to
    an object of type t."""
    x = rvalue()
    lk = ty_kind[t]
    rk = ty_kind[et]
    if lk == TK_PTR:
        if rk == TK_PTR:
            lb = ty_base[t]
            rb = ty_base[et]
            c = quals_cover(ty_qual[lb], ty_qual[rb])
            if c == 0:
                error("conversion discards qualifiers from the pointer target type")
            lu = unq(lb)
            ru = unq(rb)
            if ty_kind[lu] == TK_VOID or ty_kind[ru] == TK_VOID:
                if ty_kind[lu] == TK_FUNC or ty_kind[ru] == TK_FUNC:
                    error("conversion between a function pointer and void *")
                return 0
            same = same_type(lu, ru)
            if same == 0:
                error("incompatible pointer types")
            return 0
        n = null_constant(et, ek, ev)
        if n == 1:
            iw = is_wide(et)
            if iw == 0 or ea == 0:
                return 0
        ii = is_integer(et)
        if ii == 1:
            error("pointer from integer without a cast")
        error("incompatible types in conversion to a pointer")
    if rk == TK_PTR:
        if lk == TK_BOOL:
            return 0
        error("integer from pointer without a cast")
    ra = is_record(t)
    rb = is_record(et)
    if ra == 1 or rb == 1:
        u = unq(t)
        if u != et:
            error("incompatible types")
    return 0


def assign_expr():
    global ek, ev, ea, eb, et, top, asg_result
    x = conditional()
    t = tok
    if t != 61 and (t < T_ADDA or t > T_SHRA):
        return 0
    check_lvalue()
    lk = ek
    lv = ev
    la = ea
    lt = et
    lb = eb
    lbits = eimm
    next_token()
    ir = is_record(lt)
    if ir == 1:
        if t != 61:
            error("invalid operands to compound assignment")
        x = assign_expr()
        x = rvalue()
        u = unq(lt)
        if et != u:
            error("incompatible types in assignment")
        copy_record(lk, lv, la)
        ek = lk
        ev = lv
        ea = la
        et = lt
        return 0
    iw = is_wide(lt)
    if t != 61:
        bt = 43
        if t == T_SUBA:
            bt = 45
        elif t == T_MULA:
            bt = 42
        elif t == T_DIVA:
            bt = 47
        elif t == T_MODA:
            bt = 37
        elif t == T_ANDA:
            bt = 38
        elif t == T_ORA:
            bt = 124
        elif t == T_XORA:
            bt = 94
        elif t == T_SHLA:
            bt = T_SHL
        elif t == T_SHRA:
            bt = T_SHR
        ck = E_TEMP
        if lk == E_BITF:
            cur = bitf_value(lb, lv, la, lbits, 1)
        elif iw == 1:
            ek = lk
            ev = lv
            ea = la
            et = lt
            cur = wide_regs()
            ck = ek
        else:
            cur = load_lvalue(lk, lv, la)
        x = assign_expr()
        x = binary_op(bt, ck, cur, lt, 0)
    else:
        x = assign_expr()
        x = check_assign(lt)
    if lk == E_BITF:
        x = convert(lt)
        r = to_reg()
        f = bitf_store(lb, lv, la, lbits, r)
        ek = E_TEMP
        ev = f
        et = lt
        return 0
    if iw == 1:
        x = convert(lt)
        store_wide(lk, lv, la)
        if lk == E_LOCAL:
            ek = E_LOCAL
            ev = lv
        et = lt
        asg_result = 1
        return 0
    x = convert(lt)
    x = store(lk, lv, la)
    et = lt
    asg_result = 1
    return 0


def expression():
    x = assign_expr()
    while tok == 44:
        x = rvalue()
        free_desc()
        next_token()
        x = assign_expr()
    return 0


def constant_expression():
    x = conditional()
    x = rvalue()
    if ek == E_FUNC:
        return global_value[ev]
    if ek != E_CONST:
        error("expression is not a constant")
    return ev


# ---------------------------------------------------------------------------
# Initializers


def init_global(t, off):
    """Constant initializer for an object of type t at init_buf offset off; returns the element count."""
    global it_kind
    it_kind = IT_BUF
    c = init_top(t, off)
    return c


def init_local(t, reg):
    """Initializer for a local object of type t in registers starting at reg; returns the element count."""
    global it_kind, it_base, it_mark
    sk = it_kind
    sb = it_base
    sm = it_mark
    it_kind = IT_REG
    it_base = reg
    it_mark = mark_top
    c = init_top(t, 0)
    n = init_size(t, c)
    zero_unset(n)
    it_kind = sk
    it_base = sb
    it_mark = sm
    return c


def init_size(t, count):
    """Size of the object of type t initialized with count elements."""
    if ty_kind[t] == TK_ARRAY and ty_len[t] < 0:
        return count * ty_size[ty_base[t]]
    return ty_size[t]


def init_top(t, off):
    """Initializer after '=' (or the braces of a compound literal) for type t; returns the element count."""
    ag = is_aggregate(t)
    if ag == 1 and tok != 123:
        ca = is_char_array(t)
        if ca == 1 and tok == T_STR:
            c = init_value(t, off)
            return c
        rec = is_record(t)
        if rec == 1 and (it_kind == IT_REG or it_kind == IT_MEM):
            init_put_value(t, off)
            return 1
        error("invalid initializer")
    c = init_value(t, off)
    return c


def is_aggregate(t):
    if ty_kind[t] == TK_ARRAY:
        return 1
    r = is_record(t)
    return r


def is_char_array(t):
    """1 if tok is a string literal that can initialize the array t."""
    if tok != T_STR or ty_kind[t] != TK_ARRAY:
        return 0
    b = ty_base[t]
    if ty_kind[b] == ty_kind[tstrtype]:
        return 1
    return 0


def mark_set(off, n):
    global mark_top
    if it_kind != IT_REG and it_kind != IT_MEM:
        return 0
    i = 0
    while i < n:
        init_mark[it_mark + off + i + 1] = 1
        i += 1
    if it_mark + off + n > mark_top:
        mark_top = it_mark + off + n
    return 0


def zero_unset(n):
    """Zero the words of the object (it_kind IT_REG or IT_MEM) that the initializer left unset, and clear the marks."""
    global top, mark_top
    j = 0
    while j < n:
        if init_mark[it_mark + j + 1] == 1:
            init_mark[it_mark + j + 1] = 0
            j += 1
            continue
        k = j
        while k < n and init_mark[it_mark + k + 1] == 0:
            k += 1
        zero_words(j, k - j)
        j = k
    mark_top = it_mark


def zero_words(off, n):
    """Zero n words of the object at offset off."""
    global top
    if n <= 6:
        i = 0
        z = 0
        if it_kind == IT_MEM:
            z = top
            top += 1
            at = emit(OP_LI, z, 0, 0)
        while i < n:
            if it_kind == IT_REG:
                at = emit(OP_LI, it_base + off + i, 0, 0)
            else:
                at = emit(OP_SW, z, it_base, off + i)
            i += 1
        if it_kind == IT_MEM:
            top = z
        return 0
    z = top
    top += 3
    at = emit(OP_LI, z, 0, 0)
    if it_kind == IT_REG:
        at = emit(OP_LEA, z + 1, 0, it_base + off)
    else:
        at = emit(OP_ADDI, z + 1, it_base, off)
    at = emit(OP_LI, z + 2, 0, n)
    loop = emit(OP_SW, z, z + 1, 0)
    at = emit(OP_ADDI, z + 1, z + 1, 1)
    at = emit(OP_ADDI, z + 2, z + 2, -1)
    at = emit(OP_BNEI, z + 2, 0, loop)
    top = z
    return 0


def buf_put(off, v, s):
    """Constant v (s: function symbol whose address it is, or 0) at offset off of a constant initializer."""
    if it_kind == IT_BUF:
        init_buf[off + 1] = v
        init_fsym[off + 1] = s
    else:
        cl_buf[off + 1] = v
        cl_fsym[off + 1] = s


def put_const_word(off, v):
    """Constant word v at offset off of the object being initialized."""
    global top
    if it_kind == IT_BUF or it_kind == IT_CL:
        buf_put(off, v, 0)
    elif it_kind == IT_REG:
        at = emit(OP_LI, it_base + off, 0, v)
    else:
        r = top
        at = emit(OP_LI, r, 0, v)
        at = emit(OP_SW, r, it_base, off)
    x = mark_set(off, 1)


def init_put_const(t, off):
    """Constant initializer for the scalar t at offset off (it_kind IT_BUF or IT_CL)."""
    v = constant_expression()
    x = check_assign(t)
    vt = et
    fs = 0
    if init_bits > 0:
        x = convert(t)
        v = ev
        vt = et
    if ek == E_FUNC:
        fs = ev
        if global_value[fs] != 0:
            fs = 0
    wt = is_wide(t)
    wv = is_wide(vt)
    if wt == 1 or wv == 1:
        if ek != E_CONST:
            error("invalid initializer")
        x = convert(t)
        buf_put(off, ev, 0)
        if wt == 1:
            buf_put(off + 1, ea, 0)
        return 0
    if ty_kind[t] == TK_BOOL:
        if v != 0:
            v = 1
        buf_field(off, v)
        return 0
    if ty_kind[vt] == TK_DOUBLE and ty_kind[t] != TK_DOUBLE:
        ii = is_integer(t)
        if ii == 0:
            error("invalid initializer")
        v = ftoi(v)
        vt = TY_INT
    ia = is_integer(t)
    ib = is_integer(vt)
    if ty_kind[t] == TK_BOOL:
        if v != 0:
            v = 1
    elif ia == 1 and ib == 1:
        if ty_kind[t] == TK_UINT:
            v = to_u(v)
        elif ty_kind[vt] == TK_UINT:
            v = to_s(v)
    if init_bits > 0:
        buf_field(off, v)
        return 0
    buf_put(off, v, fs)
    return 0


def buf_field(off, v):
    """Constant v for the member at offset off: a bit-field (init_bits) or a word."""
    global init_bits
    if init_bits == 0:
        buf_put(off, v, 0)
        return 0
    pos = init_bits % 4096 // 64
    p = pow2(init_bits % 64)
    u = to_u(v)
    u = u % p
    w = init_buf[off + 1]
    if it_kind == IT_CL:
        w = cl_buf[off + 1]
    q = pow2(pos)
    w = bitop(124, w, u * q)
    buf_put(off, w, 0)
    init_bits = 0
    return 0


def init_put_value(t, off):
    """Initializer expression for the object of type t at offset off (it_kind IT_REG or IT_MEM)."""
    global top, init_bits, init_pend
    saved = top
    if init_pend == 1:
        init_pend = 0
    else:
        x = assign_expr()
    rec = is_record(t)
    if rec == 1:
        x = rvalue()
        u = unq(t)
        if et != u:
            error("incompatible types in initialization")
        if it_kind == IT_REG:
            copy_record(E_LOCAL, it_base + off, 0)
        else:
            copy_record(E_DEREF, it_base, off)
    elif init_bits > 0:
        x = check_assign(t)
        x = convert(t)
        r = to_reg()
        if init_mark[it_mark + off + 1] == 0:
            if it_kind == IT_REG:
                at = emit(OP_LI, it_base + off, 0, 0)
            else:
                z = top
                at = emit(OP_LI, z, 0, 0)
                at = emit(OP_SW, z, it_base, off)
        if it_kind == IT_REG:
            f = bitf_store(E_LOCAL, it_base + off, 0, init_bits, r)
        else:
            f = bitf_store(E_DEREF, it_base, off, init_bits, r)
        init_bits = 0
    else:
        x = check_assign(t)
        x = convert(t)
        iw = is_wide(t)
        if it_kind == IT_REG:
            x = place(it_base + off)
        elif iw == 1:
            store_wide(E_DEREF, it_base, off)
        else:
            r = to_reg()
            at = emit(OP_SW, r, it_base, off)
    top = saved
    x = mark_set(off, ty_size[t])


def init_string(t, off):
    """tok is a string literal initializing the char array t at offset off; returns the element count."""
    global top
    string_literal()
    count = ty_len[et]
    n = ty_len[t]
    if n >= 0 and count - 1 > n:
        error("initializer-string for array is too long")
    total = count
    if n >= 0 and n < count:
        total = n
    if it_kind == IT_REG and top < it_base + off + total:
        top = it_base + off + total
    i = 0
    while i < total:
        put_const_word(off + i, mem[ev + i])
        i += 1
    return count


def init_value(t, off):
    """Initializer for the subobject of type t at offset off; returns the element count."""
    global top, init_pend
    ca = is_char_array(t)
    ag = is_aggregate(t)
    if tok == 123:
        next_token()
        ca = is_char_array(t)
        if ca == 1:
            c = init_string(t, off)
            if tok == 44:
                next_token()
            expect(125, "'}'")
            return c
        c = 1
        if ag == 1:
            c = init_agg(t, off, 1)
        else:
            if tok == 125:
                error("empty scalar initializer")
            c = init_value(t, off)
            if tok == 44:
                next_token()
        expect(125, "'}'")
        return c
    if ca == 1 and tok == T_STR:
        c = init_string(t, off)
        return c
    if ag == 1:
        rec = is_record(t)
        if rec == 1 and (it_kind == IT_REG or it_kind == IT_MEM):
            if init_pend == 0:
                if it_kind == IT_REG and top < it_base + off + ty_size[t]:
                    top = it_base + off + ty_size[t]
                x = assign_expr()
                x = rvalue()
                init_pend = 1
            u = unq(t)
            if et == u:
                init_put_value(t, off)
                return 1
        c = init_agg(t, off, 0)
        return c
    if it_kind == IT_BUF or it_kind == IT_CL:
        x = init_put_const(t, off)
    else:
        init_put_value(t, off)
    return 1


def designator(t):
    """tok is '[' or '.' (or pending_name is set); reads one designator of the aggregate t and returns the element
    or member number."""
    global pending_name
    if tok == 91 and strlen(pending_name) == 0:
        if ty_kind[t] != TK_ARRAY:
            error("array index in non-array initializer")
        next_token()
        v = constant_expression()
        expect(93, "']'")
        if v < 0 or (ty_len[t] >= 0 and v >= ty_len[t]):
            error("array index in initializer exceeds array bounds")
        return v
    rec = is_record(t)
    if rec == 0:
        error("field name not in record or union initializer")
    name = pending_name
    if strlen(name) > 0:
        pending_name = ""
    else:
        next_token()
        if tok != T_ID:
            error("expected a member name")
        name = tval
        next_token()
    m = member_index(t, name)
    if m == 0:
        m = anon_member(t, name)
        if m == 0:
            error(concat("unknown field in initializer: ", name))
        pending_name = name
    return m - ty_mfirst[t]


def init_agg(t, off, mode):
    """Initializers of the array, struct or union t at offset off. mode 1: a braced list; 0: elements without
    braces of their own; 2: like 0, entered through a designator. Returns the element count."""
    global comma_eaten, top, init_bits
    arr = 0
    n = ty_len[t]
    if ty_kind[t] == TK_ARRAY:
        arr = 1
    elif ty_kind[t] == TK_UNION:
        n = 1
    i = 0
    count = 0
    sep = 0
    while True:
        des = 0
        if tok == 91 or tok == 46 or strlen(pending_name) > 0:
            des = 1
        if init_pend == 1:
            des = 0
        elif tok == 125 or (des == 1 and mode == 0):
            if sep == 1 and mode != 1:
                comma_eaten = 1
            break
        if des == 0 and n >= 0 and i >= n:
            if mode == 1:
                error("excess elements in initializer")
            if sep == 1:
                comma_eaten = 1
            break
        if des == 1:
            i = designator(t)
        if arr == 1:
            sub = ty_base[t]
            soff = off + i * ty_size[sub]
        else:
            m = ty_mfirst[t] + i
            sub = memb_type[m]
            soff = off + memb_off[m]
            if memb_bits[m] > 0:
                init_bits = bitf_code(m)
        if it_kind == IT_REG and top < it_base + soff + ty_size[sub]:
            top = it_base + soff + ty_size[sub]
        if des == 1 and (tok == 91 or tok == 46 or strlen(pending_name) > 0):
            sa = is_aggregate(sub)
            if sa == 0:
                error("designator for a member that is not an aggregate")
            x = init_agg(sub, soff, 2)
        else:
            if des == 1:
                expect(61, "'='")
            x = init_value(sub, soff)
        if mode == 2:
            mode = 0
        i += 1
        if i > count:
            count = i
        sep = 0
        if comma_eaten == 1:
            comma_eaten = 0
            sep = 1
            continue
        if tok != 44:
            break
        if mode != 1 and n >= 0 and i >= n:
            break
        next_token()
        sep = 1
    return count


def compound_literal(t):
    """tok is '{' after the type name (t); the descriptor becomes the unnamed object."""
    global ek, ev, et, top, data_end, it_kind, it_base, it_mark
    if ty_kind[t] == TK_FUNC or ty_kind[t] == TK_VOID:
        error("compound literal of a function or void type")
    sk = it_kind
    sb = it_base
    sm = it_mark
    if in_func == 0:
        if it_kind == IT_CL:
            error("nested compound literals at file scope are not supported")
        it_kind = IT_CL
        c = init_value(t, 0)
        if ty_kind[t] == TK_ARRAY and ty_len[t] < 0:
            set_array_length(t, c)
        addr = data_end + 1
        n = ty_size[t]
        if addr + n > LIST_LIMIT:
            error("compound literal does not fit in memory")
        data_end += n
        i = 1
        while i <= n:
            mem[addr + i - 1] = cl_buf[i]
            if cl_fsym[i] != 0:
                add_data_fixup(addr + i - 1, cl_fsym[i])
            cl_buf[i] = 0
            cl_fsym[i] = 0
            i += 1
    else:
        rb = top
        top += 1
        li = emit(OP_LI, rb, 0, 0)
        it_kind = IT_MEM
        it_base = rb
        it_mark = mark_top
        c = init_value(t, 0)
        if ty_kind[t] == TK_ARRAY and ty_len[t] < 0:
            set_array_length(t, c)
        n = ty_size[t]
        zero_unset(n)
        addr = data_end + 1
        if addr + n > LIST_LIMIT:
            error("compound literal does not fit in memory")
        data_end += n
        fc[li] = addr
        top = rb
    it_kind = sk
    it_base = sb
    it_mark = sm
    ek = E_GLOBAL
    ev = addr
    et = t


def add_data_fixup(addr, s):
    global ndfix
    if ndfix >= 1000:
        error("too many function addresses in initializers")
    ndfix += 1
    dfix_addr[ndfix] = addr
    dfix_sym[ndfix] = s


# ---------------------------------------------------------------------------
# Statements


def declaration():
    """Local declaration; tok is at the specifiers."""
    global nactive, top
    base = specifiers()
    st = storage
    fs = func_spec
    rg = reg_spec
    if tok == 59:
        next_token()
        return 0
    while True:
        name = parse_decl(base)
        t = dtype
        if strlen(name) == 0:
            error("expected a name in a declaration")
        if fs == 1 and (ty_kind[t] != TK_FUNC or st == S_TYPEDEF):
            error(concat("inline or _Noreturn on something that is not a function: ", name))
        if st == S_TYPEDEF:
            add_local(name, 0, t)
            local_kind[nlocal] = L_TYPEDEF
        elif ty_kind[t] == TK_FUNC:
            s = find_global(name)
            if s == 0:
                s = add_global(name, G_FUNC, 0, t)
            elif global_kind[s] == G_LAZY:
                global_kind[s] = G_FUNC
                global_value[s] = 0
                global_type[s] = t
            elif global_kind[s] == G_FUNC:
                same = same_type(global_type[s], t)
                if same == 0:
                    error(concat("conflicting types for ", name))
        elif st == S_EXTERN:
            if tok == 61:
                error(concat("initializer for a block scope extern: ", name))
            s = find_global(name)
            s = file_variable(s, name, t, S_EXTERN)
            add_local(name, s, t)
            local_kind[nlocal] = L_GLOBAL
        elif st == S_STATIC:
            s = global_variable(concat(".", name), t, name)
        else:
            if ty_kind[t] == TK_VOID:
                error(concat("variable has void type: ", name))
            ir = is_record(t)
            if ir == 1 and ty_len[t] < 0:
                error(concat("storage size isn't known: ", name))
            r = nactive
            sized = 1
            if ty_kind[t] == TK_ARRAY and ty_len[t] < 0:
                sized = 0
            if sized == 1:
                nactive = r + ty_size[t]
                top = nactive
                add_local(name, r, t)
                local_regq[nlocal] = rg
            if tok == 61:
                next_token()
                if sized == 0:
                    top = r + 1
                count = init_local(t, r)
                if sized == 0:
                    set_array_length(t, count)
            elif sized == 0:
                error(concat("array size missing in ", name))
            nactive = r + ty_size[t]
            top = nactive
            if sized == 0:
                add_local(name, r, t)
                local_regq[nlocal] = rg
        if tok != 44:
            break
        next_token()
    expect(59, "';'")
    return 0


def compound():
    global nactive, top
    expect(123, "'{'")
    saved_active = nactive
    saved_locals = nlocal
    while tok != 125:
        if tok == T_EOF:
            error("expected '}' at end of input")
        sa = 0
        if tok == T_ID:
            sa = same_word(tval, "_Static_assert")
        sd = starts_decl()
        if sa == 1:
            static_assert()
        elif sd == 1:
            x = declaration()
        else:
            statement()
    next_token()
    drop_locals(saved_locals)
    nactive = saved_active
    top = nactive


def condition_jump_false():
    expect(40, "'('")
    x = expression()
    expect(41, "')'")
    j = jump_if(0)
    return j


def patch_breaks(first, target):
    global nbreak
    i = first + 1
    while i <= nbreak:
        fc[break_at[i]] = target
        i += 1
    nbreak = first


def patch_continues(first, target):
    global ncontinue
    i = first + 1
    while i <= ncontinue:
        fc[continue_at[i]] = target
        i += 1
    ncontinue = first


def statement():
    global top, nbreak, ncontinue, continue_target, nactive, ncase, switch_default, ngoto, loop_depth
    t = tok
    if t == 123:
        compound()
    elif t == K_IF:
        next_token()
        j = condition_jump_false()
        statement()
        if tok == K_ELSE:
            next_token()
            k = emit(OP_J, 0, 0, 0)
            patch(j, length(op) + 1)
            statement()
            patch(k, length(op) + 1)
        else:
            patch(j, length(op) + 1)
    elif t == K_WHILE:
        next_token()
        head = length(op) + 1
        j = condition_jump_false()
        saved_break = nbreak
        saved_continue = ncontinue
        saved_target = continue_target
        continue_target = head
        loop_depth += 1
        statement()
        loop_depth -= 1
        at = emit(OP_J, 0, 0, head)
        patch(j, length(op) + 1)
        patch_breaks(saved_break, length(op) + 1)
        patch_continues(saved_continue, head)
        continue_target = saved_target
    elif t == K_DO:
        next_token()
        head = length(op) + 1
        saved_break = nbreak
        saved_continue = ncontinue
        saved_target = continue_target
        continue_target = 0
        loop_depth += 1
        statement()
        loop_depth -= 1
        if tok != K_WHILE:
            error("expected 'while'")
        next_token()
        patch_continues(saved_continue, length(op) + 1)
        expect(40, "'('")
        x = expression()
        expect(41, "')'")
        j = jump_if(1)
        patch(j, head)
        expect(59, "';'")
        patch_breaks(saved_break, length(op) + 1)
        continue_target = saved_target
    elif t == K_FOR:
        next_token()
        expect(40, "'('")
        saved_active = nactive
        saved_locals = nlocal
        sd = starts_decl()
        if sd == 1:
            x = declaration()
        else:
            if tok != 59:
                x = expression()
                free_desc()
            expect(59, "';'")
        top = nactive
        cond = length(op) + 1
        j = 0
        if tok != 59:
            x = expression()
            j = jump_if(0)
        expect(59, "';'")
        to_body = emit(OP_J, 0, 0, 0)
        step = length(op) + 1
        if tok != 41:
            x = expression()
            free_desc()
        top = nactive
        expect(41, "')'")
        at = emit(OP_J, 0, 0, cond)
        patch(to_body, length(op) + 1)
        saved_break = nbreak
        saved_continue = ncontinue
        saved_target = continue_target
        continue_target = step
        loop_depth += 1
        statement()
        loop_depth -= 1
        at = emit(OP_J, 0, 0, step)
        patch(j, length(op) + 1)
        patch_breaks(saved_break, length(op) + 1)
        patch_continues(saved_continue, step)
        continue_target = saved_target
        drop_locals(saved_locals)
        nactive = saved_active
    elif t == K_BREAK:
        if loop_depth == 0 and switch_depth == 0:
            error("break statement not within a loop or switch")
        next_token()
        at = emit(OP_J, 0, 0, 0)
        nbreak += 1
        break_at[nbreak] = at
        expect(59, "';'")
    elif t == K_CONTINUE:
        if loop_depth == 0:
            error("continue statement not within a loop")
        next_token()
        at = emit(OP_J, 0, 0, continue_target)
        if continue_target == 0:
            ncontinue += 1
            continue_at[ncontinue] = at
        expect(59, "';'")
    elif t == K_RETURN:
        next_token()
        if tok == 59:
            if ty_kind[return_type] != TK_VOID:
                error("return with no value in a function returning non-void")
            at = emit(OP_RET, 0, 0, 0)
        else:
            if ty_kind[return_type] == TK_VOID:
                error("return with a value in a function returning void")
            x = expression()
            rr = is_record(return_type)
            iw = is_wide(return_type)
            if rr == 1:
                x = rvalue()
                u = unq(return_type)
                if et != u:
                    error("incompatible types in return")
                copy_record(E_DEREF, 0, 0)
                at = emit(OP_RET, 0, 0, 0)
            elif iw == 1:
                x = check_assign(return_type)
                x = convert(return_type)
                store_wide(E_DEREF, 0, 0)
                at = emit(OP_RET, 0, 0, 0)
            else:
                x = check_assign(return_type)
                x = convert(return_type)
                r = to_reg()
                at = emit(OP_RET, r, 0, 0)
        expect(59, "';'")
    elif t == K_SWITCH:
        switch_statement()
    elif t == K_CASE:
        if switch_depth == 0:
            error("case label not within a switch statement")
        next_token()
        v = constant_expression()
        expect(58, "':'")
        x = convert(switch_type)
        v = ev
        h = 0
        sw = is_wide(switch_type)
        if sw == 1:
            h = ea
        i = switch_first + 1
        while i <= ncase:
            if case_val[i] == v and case_hi[i] == h:
                error("duplicate case value")
            i += 1
        ncase += 1
        case_val[ncase] = v
        case_hi[ncase] = h
        case_at[ncase] = length(op) + 1
        if tok == 125:
            error("label at end of compound statement")
        statement()
    elif t == K_DEFAULT:
        if switch_depth == 0:
            error("default label not within a switch statement")
        next_token()
        expect(58, "':'")
        if switch_default != 0:
            error("multiple default labels in one switch")
        switch_default = length(op) + 1
        if tok == 125:
            error("label at end of compound statement")
        statement()
    elif t == K_GOTO:
        gl = tline
        next_token()
        if tok != T_ID:
            error("expected a label name")
        k = label_index(tval)
        next_token()
        expect(59, "';'")
        at = emit(OP_J, 0, 0, label_addr[k])
        if label_addr[k] == 0:
            ngoto += 1
            goto_at[ngoto] = at
            goto_label[ngoto] = k
            goto_line[ngoto] = gl
    elif t == 59:
        next_token()
    else:
        lab = 0
        if t == T_ID:
            lab = at_label()
        if lab == 1:
            k = label_index(tval)
            if label_addr[k] != 0:
                error(concat("duplicate label ", tval))
            label_addr[k] = length(op) + 1
            next_token()
            next_token()
            if tok == 125:
                error("label at end of compound statement")
            statement()
        else:
            x = expression()
            free_desc()
            expect(59, "';'")
    top = nactive


def at_label():
    """tok is an identifier: 1 if a ':' (not part of an operator) follows it."""
    p = lpos
    while p <= llen and char_class[code_of(char_at(line, p)) + 1] == CL_SPACE:
        p += 1
    if code_of(char_at(line, p)) != 58:
        return 0
    return 1


def label_index(name):
    global label_names, nlabel
    key = name_key(name)
    p = index_of(label_names, key)
    if p > 0:
        return (p - 1) // NAME_WIDTH + 1
    label_names = concat(label_names, key)
    nlabel += 1
    label_addr[nlabel] = 0
    label_text[nlabel] = name
    return nlabel


def switch_statement():
    """The value goes to a reserved register; the body comes first and a table of BEQI follows it."""
    global nactive, top, ncase, switch_first, switch_default, switch_depth, switch_type
    next_token()
    expect(40, "'('")
    x = expression()
    expect(41, "')'")
    saved_type = switch_type
    ii = is_integer(et)
    sw = is_wide(et)
    if ii == 0 and sw == 0:
        error("switch quantity not an integer")
    switch_type = TY_INT
    if ty_kind[et] == TK_UINT:
        switch_type = TY_UINT
    elif sw == 1:
        switch_type = et
    v = nactive
    x = place(v)
    nactive = v + 1 + sw
    top = nactive
    to_table = emit(OP_J, 0, 0, 0)
    saved_first = switch_first
    saved_default = switch_default
    saved_break = nbreak
    switch_first = ncase
    switch_default = 0
    switch_depth += 1
    statement()
    to_end = emit(OP_J, 0, 0, 0)
    patch(to_table, length(op) + 1)
    i = switch_first + 1
    while i <= ncase:
        if sw == 1:
            at = emit(OP_BNEI, v + 1, case_hi[i], 0)
            patch(at, at + 2)
        at = emit(OP_BEQI, v, case_val[i], case_at[i])
        i += 1
    to_default = emit(OP_J, 0, 0, switch_default)
    end = length(op) + 1
    patch(to_end, end)
    if switch_default == 0:
        patch(to_default, end)
    patch_breaks(saved_break, end)
    ncase = switch_first
    switch_type = saved_type
    switch_first = saved_first
    switch_default = saved_default
    switch_depth -= 1
    nactive = v
    top = nactive


# ---------------------------------------------------------------------------
# External declarations


def main_args(r):
    """main(argc, argv) gets argc = 1 and argv = {"", NULL}; argv is in register r."""
    global data_end
    addr = data_end + 1
    if addr + 3 > LIST_LIMIT:
        error("global data does not fit in memory: argv")
    data_end += 3
    mem[addr] = addr + 2
    mem[addr + 1] = 0
    mem[addr + 2] = 0
    at = emit(OP_LI, 0, 0, 1)
    at = emit(OP_LI, r, 0, addr)


def function_body(s, t):
    """tok is '{' of the definition of function s with type t."""
    global nactive, top, return_type, frame_size, in_func, label_names, nlabel, ngoto, tline, cur_func
    if global_value[s] != 0:
        n = global_name(s)
        error(concat("redefinition of ", n))
    cur_func = global_name(s)
    entry = length(op) + 1
    global_value[s] = entry
    global_type[s] = t
    return_type = ty_base[t]
    drop_locals(0)
    reg = 0
    rr = is_multi(return_type)
    if rr == 1:
        p = pointer_to(return_type)
        add_local("__ret", 0, p)
        reg = 1
    i = 1
    while i <= last_np:
        pt = param_type[last_pbase + i]
        c = is_complete(pt)
        if c == 0:
            error(concat("parameter has incomplete type: ", param_name[last_pbase + i]))
        add_local(param_name[last_pbase + i], reg, pt)
        local_regq[nlocal] = param_reg[last_pbase + i]
        reg += ty_size[pt]
        i += 1
    nactive = reg
    if ty_len[t] >= VARIADIC:
        p = pointer_to(TY_INT)
        add_local("__va_area", reg, p)
        nactive += 1
    top = nactive
    frame_size = nactive
    if last_np >= 2 and lib_info[3] == 0 and strlen(cur_func) == 4 and index_of(cur_func, "main") == 1:
        main_args(ty_size[param_type[last_pbase + 1]])
    in_func = 1
    label_names = ""
    nlabel = 0
    ngoto = 0
    compound()
    at = emit(OP_LI, 0, 0, 0)
    at = emit(OP_RET, 0, 0, 0)
    frame[entry] = frame_size
    i = 1
    while i <= ngoto:
        k = goto_label[i]
        if label_addr[k] == 0:
            tline = goto_line[i]
            error(concat("label used but not defined: ", label_text[k]))
        fc[goto_at[i]] = label_addr[k]
        i += 1
    in_func = 0
    drop_locals(0)


def copy_init(addr, size):
    """Move an initializer from init_buf to mem[addr…]."""
    i = 1
    while i <= size:
        mem[addr + i - 1] = init_buf[i]
        if init_fsym[i] != 0:
            add_data_fixup(addr + i - 1, init_fsym[i])
        init_buf[i] = 0
        init_fsym[i] = 0
        i += 1


def global_variable(name, t, alias):
    """Allocates a new object with static storage duration, with its initializer if one follows; alias, if not
    empty, is the block scope name of a static local. The name is in scope in its own initializer."""
    if ty_kind[t] == TK_VOID:
        error(concat("variable has void type: ", name))
    ir = is_record(t)
    if ir == 1 and ty_len[t] < 0:
        error(concat("storage size isn't known: ", name))
    s = 0
    if ty_kind[t] != TK_ARRAY or ty_len[t] >= 0:
        s = new_static(name, t, alias)
    init = 0
    if tok == 61:
        next_token()
        count = init_global(t, 0)
        if ty_kind[t] == TK_ARRAY and ty_len[t] < 0:
            set_array_length(t, count)
        init = 1
    elif ty_kind[t] == TK_ARRAY and ty_len[t] < 0:
        error(concat("array size missing in ", name))
    if s == 0:
        s = new_static(name, t, alias)
    if init == 1:
        copy_init(global_value[s], ty_size[t])
    global_init[s] = init
    return s


def complete_tentative(s):
    """A tentative definition of an array of unknown size gets one element at the end of the source."""
    global data_end
    t = array_of(ty_base[global_type[s]], 1)
    if data_end + ty_size[t] > LIST_LIMIT:
        error("global data does not fit in memory")
    mem[global_value[s]] = data_end + 1
    global_kind[s] = G_VAR
    global_value[s] = data_end + 1
    global_type[s] = t
    global_init[s] = 0
    data_end += ty_size[t]


def new_static(name, t, alias):
    global data_end
    addr = data_end + 1
    if addr + ty_size[t] > LIST_LIMIT:
        error(concat("global data does not fit in memory: ", name))
    data_end += ty_size[t]
    s = add_global(name, G_VAR, addr, t)
    if strlen(alias) > 0:
        add_local(alias, s, t)
        local_kind[nlocal] = L_GLOBAL
    return s


def file_variable(s, name, t, st):
    """File scope object declaration (or a block scope extern); s is the symbol already declared, or 0."""
    global data_end
    unsized = 0
    if ty_kind[t] == TK_ARRAY and ty_len[t] < 0 and tok != 61:
        unsized = 1
    if s == 0:
        if st == S_EXTERN and tok != 61:
            v = lib_lookup(name)
            if v > 0:
                s = add_global(name, G_VAR, v, t)
                global_init[s] = 1
                return s
        if unsized == 1 and st != S_STATIC:
            if data_end + 1 > LIST_LIMIT:
                error(concat("global data does not fit in memory: ", name))
            data_end += 1
            s = add_global(name, G_EXTARR, data_end, t)
            if st != S_EXTERN:
                global_init[s] = 2
            return s
        s = global_variable(name, t, "")
        return s
    if global_kind[s] == G_EXTARR:
        same = same_type(global_type[s], t)
        if same == 0:
            error(concat("conflicting types for ", name))
        if unsized == 1:
            if st != S_EXTERN and global_init[s] < 2:
                global_init[s] += 2
            return s
        cell = global_value[s]
        d = global_variable(name, t, "")
        global_kind[s] = G_VAR
        global_value[s] = global_value[d]
        global_type[s] = global_type[d]
        global_init[s] = global_init[d]
        mem[cell] = global_value[d]
        return s
    if global_kind[s] != G_VAR:
        error(concat(name, " redeclared as a different kind of symbol"))
    same = same_type(global_type[s], t)
    if same == 0:
        error(concat("conflicting types for ", name))
    if tok == 61:
        if global_init[s] == 1:
            error(concat("redefinition of ", name))
        next_token()
        count = init_global(global_type[s], 0)
        copy_init(global_value[s], ty_size[global_type[s]])
        global_init[s] = 1
    return s


def external_declaration():
    global nparam
    nparam = 0
    if tok == T_ID:
        sa = same_word(tval, "_Static_assert")
        if sa == 1:
            static_assert()
            return 0
    base = specifiers()
    st = storage
    fs = func_spec
    if tok == 59:
        next_token()
        return 0
    while True:
        name = parse_decl(base)
        t = dtype
        if strlen(name) == 0:
            error("expected a name in a declaration")
        if fs == 1 and (ty_kind[t] != TK_FUNC or st == S_TYPEDEF):
            error(concat("inline or _Noreturn on something that is not a function: ", name))
        s = find_global(name)
        if st == S_TYPEDEF:
            if s == 0:
                s = add_global(name, G_TYPEDEF, 0, t)
            else:
                same = 0
                if global_kind[s] == G_TYPEDEF:
                    same = same_type(global_type[s], t)
                if same == 0:
                    error(concat("redefinition of ", name))
        elif ty_kind[t] == TK_FUNC:
            if s > 0 and global_kind[s] == G_LAZY:
                global_kind[s] = G_FUNC
                global_value[s] = 0
                global_type[s] = t
            if s == 0:
                s = add_global(name, G_FUNC, 0, t)
            elif global_kind[s] != G_FUNC and global_kind[s] != G_SYSCALL:
                error(concat(name, " redeclared as a different kind of symbol"))
            elif last_knr == 0:
                same = same_type(global_type[s], t)
                if same == 0:
                    error(concat("conflicting types for ", name))
            if last_knr == 1 and tok != 123 and tok != 59 and tok != 44:
                knr_declarations()
            if tok == 123:
                function_body(s, t)
                return 0
        else:
            s = file_variable(s, name, t, st)
        if tok != 44:
            break
        next_token()
    expect(59, "';'")
    return 0


def knr_declarations():
    """Parameter declarations of an old-style function definition, up to '{'."""
    global last_pbase, last_np, nparam
    kb = last_pbase
    kn = last_np
    kp = nparam
    while tok != 123:
        b = specifiers()
        if (storage != S_NONE and storage != S_EXTERN) or func_spec == 1:
            error("storage class or function specifier in a parameter declaration")
        while True:
            name = parse_decl(b)
            t = dtype
            last_pbase = kb
            last_np = kn
            nparam = kp
            if ty_kind[t] == TK_ARRAY:
                t = pointer_to(ty_base[t])
            elif ty_kind[t] == TK_FUNC:
                t = pointer_to(t)
            i = 1
            found = 0
            while i <= kn:
                sw = same_word(param_name[kb + i], name)
                if sw == 1:
                    param_type[kb + i] = t
                    found = 1
                i += 1
            if found == 0:
                error(concat("declaration for parameter that is not in the list: ", name))
            if tok != 44:
                break
            next_token()
        expect(59, "';'")


def lib_lookup(name):
    """Address of a function or variable of the precompiled library, or 0."""
    if lib_info[3] == 1:
        return 0
    key = name_key(name)
    p = index_of(lib_names[1], key)
    if p == 0:
        return 0
    return lib_values[(p - 1) // NAME_WIDTH + 1]


def link_symbol(s):
    """Resolve the undefined function symbol s from the library: its value becomes -(function number) and the
    function, with the functions it needs, is marked."""
    if global_value[s] != 0:
        return 0
    n = global_name(s)
    v = lib_lookup(n)
    if v == 0:
        error(concat("undefined reference to ", n))
    global_value[s] = v
    if v < 0:
        f = 0 - v
        i = lib_dfirst[f]
        last = i + lib_dcount[f]
        while i < last:
            lib_need[lib_deps[i]] = 1
            i += 1
    return 0


def place_library():
    """Append the marked library functions to the code, relocating their code addresses."""
    pos = length(op) + 1
    f = 1
    while f <= lib_info[4]:
        if lib_need[f] == 1:
            lib_pos[f] = pos
            pos += lib_flen[f]
        f += 1
    if pos - 1 > LIST_LIMIT and lib_info[3] == 0:
        error(concat(concat("program too large: ", pos - 1), " instructions with the library (at most 5000)"))
    f = 1
    while f <= lib_info[4]:
        if lib_need[f] == 1:
            j = lib_fstart[f]
            last = j + lib_flen[f]
            while j < last:
                if j <= LIB_CHUNK:
                    o = lib_op[j]
                    a = lib_fa[j]
                    b = lib_fb[j]
                    c = lib_fc[j]
                    fr = lib_frame[j]
                    rl = lib_rel[j]
                else:
                    k = j - LIB_CHUNK
                    o = lib_op2[k]
                    a = lib_fa2[k]
                    b = lib_fb2[k]
                    c = lib_fc2[k]
                    fr = lib_frame2[k]
                    rl = lib_rel2[k]
                if is_target[o + 1] == 1 or rl == 1:
                    g = 0
                    if c <= LIB_CHUNK:
                        g = lib_owner[c]
                    else:
                        g = lib_owner2[c - LIB_CHUNK]
                    c = c - lib_fstart[g] + lib_pos[g]
                push(op, o)
                push(fa, a)
                push(fb, b)
                push(fc, c)
                push(frame, fr)
                j += 1
        f += 1


def reset():
    """Clear what an earlier compilation and run left behind, and load the library's code and data."""
    i = 1
    while i <= nty:
        ty_ptr[i] = 0
        ty_qlist[i] = 0
        i += 1
    hi = data_end
    if length(op) > STUB_LEN:
        hi = length(mem)
    i = 1
    while i <= hi:
        mem[i] = 0
        i += 1
    while length(op) > STUB_LEN:
        pop(op)
        pop(fa)
        pop(fb)
        pop(fc)
        pop(frame)
    i = 1
    while i <= lib_info[4]:
        lib_need[i] = 0
        i += 1
    i = 1
    while i <= lib_info[2]:
        mem[i] = lib_data[i]
        i += 1
    i = 1
    while i <= nmacro:
        mac_active[i] = 0
        i += 1
    i = 1
    while i <= NHEADERS:
        hdr_done[i] = 0
        i += 1
    while length(output) > 0:
        pop(output)
    reset_globals()


def compile():
    global nlines, lno, data_end, ln, lshift
    reset()
    data_end = lib_info[2]
    init_tables()
    f = function_returning(TY_INT, 1)
    s = add_global("__sys_putc", G_SYSCALL, SYS_PUTC, f)
    s = add_global("__exit", G_SYSCALL, SYS_EXIT, f)
    f = function_returning(TY_INT, 0)
    s = add_global("__sys_getc", G_SYSCALL, SYS_GETC, f)
    p = pointer_to(TY_VOID)
    f = function_returning(p, 1)
    s = add_global("__sbrk", G_SYSCALL, SYS_SBRK, f)
    nlines = length(source)
    lno = 0
    ln = 0
    lshift = 0
    include_header(1)
    if length(op) == 0:
        at = emit(OP_CALL, 0, 0, 0)
        at = emit(OP_SYS, 0, 0, SYS_EXIT)
    next_token()
    while tok != T_EOF:
        x = external_declaration()
    if cond_depth > 0:
        error("unterminated #if")
    i = 1
    while i <= nfixup:
        link_symbol(fixup_sym[i])
        i += 1
    i = 1
    while i <= ndfix:
        link_symbol(dfix_sym[i])
        i += 1
    i = 1
    while i <= nglobal:
        if global_kind[i] == G_EXTARR and global_init[i] >= 2:
            complete_tentative(i)
        elif global_kind[i] == G_EXTARR and global_init[i] == 1:
            n = global_name(i)
            error(concat("undefined reference to ", n))
        i += 1
    xs = 0
    if lib_info[3] == 0:
        s = find_global("atexit")
        if s > 0 and global_value[s] < 0:
            xs = find_global("exit")
            if xs == 0:
                f = function_returning(TY_VOID, 1)
                xs = add_global("exit", G_FUNC, 0, f)
            if global_kind[xs] == G_LAZY:
                global_kind[xs] = G_FUNC
                global_value[xs] = 0
            link_symbol(xs)
    place_library()
    i = 1
    while i <= nfixup:
        s = fixup_sym[i]
        v = global_value[s]
        if v < 0:
            v = lib_pos[0 - v]
        fc[fixup_at[i]] = v
        i += 1
    i = 1
    while i <= ndfix:
        s = dfix_sym[i]
        v = global_value[s]
        if v < 0:
            v = lib_pos[0 - v]
        mem[dfix_addr[i]] = v
        i += 1
    if lib_info[3] == 0:
        s = find_global("main")
        if s == 0 or global_kind[s] != G_FUNC or global_value[s] == 0:
            error("undefined reference to main")
        fc[1] = global_value[s]
        if xs > 0:
            v = global_value[xs]
            if v < 0:
                v = lib_pos[0 - v]
            op[2] = OP_CALL
            fc[2] = v
    start_program(data_end)

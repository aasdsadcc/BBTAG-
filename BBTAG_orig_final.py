"""BBTAG_orig.exe 最终版联机补丁源码  |  2026-12-16 进房优化版

Python 3.12 标准库，离线运行。输入是首次修改前保存的 BBTAG_Sync/BBTAG_orig.exe.bak。
在游戏目录运行时，可用以下命令（脚本位置按实际路径填写）。

    python BBTAG_orig_final.py BBTAG_Sync/BBTAG_orig.exe.bak --compare BBTAG_orig.exe
    python BBTAG_orig_final.py BBTAG_Sync/BBTAG_orig.exe.bak --output out/BBTAG_orig.exe

不指定输出或比较文件时，只在内存中构建并核对摘要。拒绝覆盖任何已有文件。
对战和观战部分按本地备份差异补写，首发和进房部分整理自原有的构建脚本。
这里只包含补丁代码。游戏原厂工程、此前已存在于备份中的修改、独立插件和配置不在本文件中。
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from struct import iter_unpack, pack, unpack_from


ORDER = "1308bb7a89a6b1e01c6efc580898f6f408a53ee56497ba780cab1e7bf1b7d98b"
FINAL = "a7e2757c0f5da17da142526aafc808f4208983319561b4001c0e5f85241998cd"
LOBBY_TICKS = 600   # 房间列表入口等待 Steam 结果和地址
HOST_TICKS = 1200   # 地址有效后，单独等待房主应答
RETRY_TICKS = 6     # 仅控制进房申请的重发间隔
BASE = "c3b4b4b95eb72835c8bd84982d56d13155de9b7ee0a4008cc9f1d723275c36e5"
P4 = "ed2df67b05d82936bf2bdafd733e69303bac287dffe2eeee4ae04c8f7bd9c236"
SPECTATOR = "5c4fc786e179c04659f9f4cb3fe5737f4e02faddfe8bf1727f27964db0db897f"

PREDICTION_FRAMES = 4
RESEND_MS = 50
BATTLE_TIMEOUT_MS = 0
SPECTATOR_TIMEOUT_MS = 0
# 运行时 input_delay.ini 的 Frames=2 优先。下面的 4 是找不到键时的值。
FALLBACK_DELAY = 4


def check(data, expected, name):
    actual = sha256(data).hexdigest()
    if actual != expected:
        raise ValueError(f"{name}: expected SHA-256 {expected}, got {actual}")


def replace(image, address, length, data):
    # 此版本 .text 的 VA 0x401000 对应文件偏移 0x400。
    offset = address - 0x401000 + 0x400
    if not 0x400 <= offset <= 0x809400 - length or len(data) != length:
        raise ValueError(f"Wrong block address or size at {address:#x}")
    image[offset:offset + length] = data


def block(image, address, length, code):
    replace(image, address, length, bytes.fromhex(code))


def setting(image, address, old, new):
    offset = address - 0x400C00
    if image[offset:offset + 4] != pack("<I", old):
        raise ValueError(f"Unexpected old value at {address:#x}")
    replace(image, address, 4, pack("<I", new))


def battle(source):
    """设置对战预测、补发、延迟、超时以及明确断开的处理。"""
    check(source, BASE, "BBTAG_orig.exe.bak")
    image = bytearray(source)
    setting(image, 0x97E9D8, 8, PREDICTION_FRAMES)
    setting(image, 0x982070, 200, RESEND_MS)
    setting(image, 0x454A47, 10000, BATTLE_TIMEOUT_MS)

    # Steam P2P 通道 3，发送模式 0。使用原有发送函数，GGPO 负责补发。
    block(image, 0x981560, 26,
          "6a03 6a00 ff7514 ff7510 83ec08 8bc4 8938 897004 8b01 8b00 ffd0")

    # 注册本地玩家时保留已选延迟，不再在这里写死 2 帧。
    block(image, 0x4542CF, 8, "89462c 8b4620 eb13")
    replace(image, 0xA5DF3C, 7, pack("<I", 0xDCE68) + bytes([0x50, 0x6A, FALLBACK_DELAY]))
    # 限定为 1..4，腾出的空间写入相对路径 .\ 的 UTF-16LE 前缀。
    clamp = bytes.fromhex("85c0 7f03 6a01 58 83f804 7e03 6a04 58 894624 c3 00")
    replace(image, 0xA5DF5A, 24, clamp + ".\\".encode("utf-16le"))

    # 双人对战同一帧重试时跳过已经提交的本地输入。
    block(image, 0x97ED6D, 5, "e94f32adff")  # 转到 0x451FC1
    block(image, 0x451FC1, 46,
          "83be847e150002 751b 69c7440e0000 038650060000 "
          "8b9648060000 395014 0f8428ce5200 6a00 ff7510 e983cd5200")

    # 正常连接时保留 GGPO 预测。旧版等待分支在 P4 中返回 0，允许继续。
    # 检测到明确断开时才走房间状态检查。
    block(image, 0x97EE0E, 6, "e8a5f10d00 5e")
    block(image, 0xA5DFB8, 68,
          "33c0 83be847e150002 752c 8b96987e1500 0b969c7e1500 f6c201 751f "
          "8b9648060000 8b8e50060000 395118 7c08 39915c0e0000 7d02 "
          "b000 8b4dfc c3 e80a1d9bff 8b4dfc c3")
    # 校验房间模式和当前阶段，保留结算、离开等已有分支。
    block(image, 0x40FD02, 46,
          "e869262900 833807 751d 83b83402000000 7517 83780458 750e "
          "83b8cc00000000 7505 e959014700 33c0 c3 6a04 58 c3")
    # 普通房间内正在对战的本机玩家，进入已有异常结束流程。
    block(image, 0x87FE82, 46,
          "50 e888afe1ff 8b9010130300 58 85d2 741a 807a570c 7514 "
          "83b8d000000000 7507 c680d00000001e 6a04 58 c3 33c0 c3")
    check(image, P4, "battle")
    return bytes(image)


def spectator(source):
    """只在有观战会话且连接状态正常时忽略观战等待超时。"""
    check(source, P4, "P4")
    image = bytearray(source)
    setting(image, 0x454B28, 10000, SPECTATOR_TIMEOUT_MS)
    # 检查会话、观战标志和状态 2。调用方根据 ZF 决定是否继续等待。
    block(image, 0x693E00, 31,
          "e86b06dcff 91 e313 80790100 740d 8b4930 e308 "
          "83b9c81d000002 c3 83c8ff c3")
    # 其他情况仍可进入原来的异常结束流程。
    block(image, 0x6A8C79, 21, "f6470720 7411 e87cb1feff 740a 6a1e 8f86d0000000")
    check(image, SPECTATOR, "spectator")
    return bytes(image)


def order_sync(old):
    """首发与后援顺序。确认双方记录后再保存开局快照。"""
    img = bytearray(old)
    # Only replace blocks of the existing selector and its order message handlers.
    # Keep image layout, relative control transfers and base relocations intact.
    pe = unpack_from('<I',old,60)[0]
    assert unpack_from('<I',old,pe+52)[0] == 0x400000
    rva, n = unpack_from('<II',old,pe+24+96+5*8)
    rr = set()
    pos = 8707072
    assert rva == 31141888
    while pos < 8707072+n:
        page, size = unpack_from('<II',old,pos)
        assert 8 <= size <= n and size%2==0
        for entry, in iter_unpack('<H',old[pos+8:pos+size]):
            if entry>>12:
                rr.add(0x400000+page+(entry & 4095))
        pos += size
    class Block:
        def __init__(self,base,end):
            self.start=base
            self.end=end
            self.data=bytearray()
            self.labels={}
            self.fixups=[]
        def emit(self,h):
            self.data += bytes.fromhex(h)
        def label(self,k):
            self.labels[k]=self.start+len(self.data)
        def branch(self,code,to,width=1):
            self.emit(code)
            self.fixups.append((len(self.data),width,to))
            self.data += bytes(width)
        def call(self,target):
            self.branch('e8',target,4)
        def jump(self,target):
            self.branch('e9',target,4)
        def write(self):
            size=self.end-self.start
            assert len(self.data)<=size and all(not self.start-3<=p<self.end for p in rr)
            for i,width,name in self.fixups:
                target = self.labels.get(name,name)
                distance = target-(self.start+i+width)
                self.data[i:i+width] = distance.to_bytes(width,'little',signed=True)
            a=self.start-0x400c00
            assert old[a:a+size] == img[a:a+size]
            img[a:a+size]=self.data.ljust(size,b'\x90')

    # Local button input belongs only to the local fighter. Other side still
    # consumes its remote record via the original code starting at 0x85964f.
    b=Block(0x859238,0x85924c)
    b.emit('8b4020 83e003 83e802 39d8')    # (flags&3)-2 == side
    b.branch('0f85',0x85964f,4)
    b.write()

    # Original local selector has just checked local ownership. Honor both manual
    # orders. Replace repeated team slot lookups with the same linear indexing as
    # 67c8c0/67c8f0, and leave the remote path, timer and offline flow untouched.
    # [VS+14] 0 choosing, 2 chosen/pending queue, 1 enqueued as in the old build.
    b=Block(0x859495,0x859643)
    b.emit('8b7dd4 837f1400')                  # edi = VS
    b.branch('75','resume')
    b.call(0x67c620)
    b.emit('69cb b0070000 8d9408 d4080000')   # edx = first priority
    b.emit('8b02 83bf cc0a0000 00')
    b.branch('7e','elapsed')
    b.emit('48 83f801')                       # manual: both 1,2 or 2,1
    b.branch('77','resume')
    b.emit('40 83f003 3982 600f0000')
    b.branch('75','resume')
    b.branch('eb','ready')
    b.label('elapsed')
    b.emit('83f801')                          # original timer: first == 1 ? (1,2) : (2,1)
    b.branch('74','set')
    b.emit('6a02 58')
    b.label('set')
    b.emit('8902 83f003 8982 600f0000')
    b.label('ready')
    b.emit('c74714 02000000')
    b.label('resume')
    b.jump(0x85964f)

    # Online-only finalization. Reuse space in the old timeout lookup block.
    # Do not call the snapshot writer until the exact two network records that
    # were validated have been applied to all four battle slots.
    b.label('finish')
    finish=b.labels['finish']
    b.emit('31f6')
    b.call(0x67c620)
    b.emit('89c7')
    b.call(0x69ae10)
    b.emit('8d88 396a0000 8b90 10130300 85d2')
    b.branch('0f84','wait',4)
    b.emit('8b5220 f6c202')
    b.branch('0f84','validate',4)                # spectator need not submit anything
    b.emit('83e201')       # edx = local side
    b.emit('69c2 b0070000 8b8407 d4080000 48 83f801')
    b.branch('0f87','wait',4)
    b.emit('837b1402')
    b.branch('74','send')
    b.emit('837b1401')
    b.branch('0f85','wait',4)
    # The retry slot is shared by several stages. Restore an erased retry
    # only if the slot exists and is idle. Never replace a busy slot here.
    b.emit('51 52 50')
    b.call(0x415a00)
    b.emit('83782c09')
    b.branch('76','busy')
    b.emit('8b4024 85c0')
    b.branch('74','busy')
    b.emit('83b86801000000')
    b.branch('75','busy')
    b.emit('58 5a 59')
    b.branch('eb','send')
    b.label('busy')
    b.emit('58 5a 59')
    b.branch('eb','echo')
    b.label('send')
    b.emit('51 52 50')                        # save records pointer, side and x
    b.emit('89c1 83f101 51 50 52')            # args (side,x,1-x)
    b.call(0x693890)
    b.emit('89c1')
    b.call(0x697060)
    b.emit('85c0 58 5a 59')                   # pops preserve ZF
    b.branch('74','wait')                     # coordinator absent, retry next update
    b.emit('c74314 01000000')
    b.label('echo')
    b.emit('6bd218 380411')                   # echo must agree with local order
    b.branch('75','wait')
    b.label('validate')
    b.emit('8b01 8b5118 25ffffff00 81e2ffffff00')
    b.emit('3d01000100')
    b.branch('74','ok1')
    b.emit('3d00010100')
    b.branch('75','wait')
    b.label('ok1')
    b.emit('81fa01000100')
    b.branch('74','ok2')
    b.emit('81fa00010100')
    b.branch('75','wait')
    b.label('ok2')
    for reg,off in [('c0',0x8d4),('d2',0x1084)]:
        # Low byte x in EAX/EDX maps to 1+x for this slot and 2-x for its partner.
        b.emit('0fb6'+reg+(' 40' if reg=='c0' else ' 42'))
        op = '8987' if reg=='c0' else '8997'
        b.emit(op+pack('<I',off).hex())
        b.emit('83f003' if reg=='c0' else '83f203')
        b.emit(op+pack('<I',off+0xf60).hex())
    b.emit('46')
    b.jump(0x859863)                         # original snapshot and stop retry
    b.label('wait')
    b.jump(0x85987b)
    b.write()
    b=Block(0x859814,0x859863)
    b.jump(finish)
    b.write()

    # 0x19: same length and same three legacy values at +4, +8 and +12.
    # Preserve the low bytes read by old peers. Carry match ID as two upper
    # words, marked by bytes B,T. Older senders have both markers zero.
    b=Block(0x697060,0x6970b8)
    b.emit('55 89e5')
    b.call(0x69ae10)
    b.emit('8d88 c00d0300')
    b.call(0x696780)
    b.emit('85c0')
    b.branch('74','end')
    b.emit('8b5024 89d1 c1e110 8a5510 b654 52 8a4d0c b542 51')
    b.emit('0fb75508 52 6810001900 89e1 83e880 50 51 6a0a 6a09')
    b.call(0x415a00)
    b.emit('89c1')
    b.call(0x415e20)
    b.label('end')
    b.emit('89ec 5d c20c00')
    b.write()

    # Validate tagged messages against this match and accept legacy pairs.
    # Do not stop the sender's own retry slot upon receiving the other side.
    # Mark the normal room snapshot dirty to echo the order without waiting
    # for the periodic broadcast. Original dispatcher supplies ECX.
    assert old[0x694ff1-0x400c00:0x695000-0x400c00]==bytes([0xcc])*15
    b=Block(0x694f90,0x694fff)
    b.emit('56 51')
    b.call(0x69ae10)
    b.emit('8b88 10130300 85c9')
    b.branch('74','end')
    b.emit('f64121 10')
    b.branch('74','end')
    b.emit('8db0 396a0000 8b54240c 8b4204 83f801')
    b.branch('77','end')
    b.emit('6bc018 01c6 8a4209 8a620d 6685c0')
    b.branch('74','pair')
    b.emit('663d4254')
    b.branch('75','end')
    b.emit('8b420c 668b420a 3b4124')
    b.branch('75','end')
    b.label('pair')
    b.emit('8a4208 3c01')
    b.branch('77','end')
    b.emit('88c4 80f401 3a620c')
    b.branch('75','end')
    b.emit('668906 c6460201 8b0c24 80490380')
    b.label('end')
    b.emit('59 5e c20800')
    b.write()

    # A late 0x13 character message may update the usual selection fields.
    # Preserve the order only for the two real team records that are ready.
    # The alternative individual-seat layout keeps its original clearing rule.
    b=Block(0x695117,0x69516d)
    b.emit('8b4709 894601 8a470e 884605 8a470d 884606')
    b.emit('668b470f 66894608 8a4711 884607 c6460a00')
    b.emit('8b4714 894610 8a4712 88460b')
    b.emit('8b4df4 83c12c 39ce')
    b.branch('74','team')
    b.emit('83c118 39ce')
    b.branch('75','clear')
    b.label('team')
    b.emit('807e0f01')
    b.branch('74','skip')
    b.label('clear')
    b.emit('66c7460d0000')
    b.label('skip')
    b.write()

    assert len(old)==len(img)
    return bytes(img)


def room_join(old):
    """列表进房。分开计时，等待有效地址，沿用游戏的进房请求队列。"""
    start,end = 0x6676CA,0x66779C
    offset = start-0x400C00
    assert old[offset:offset+3] == bytes.fromhex('e8 31 e3')
    # No address relocations may fall inside the replacement.
    pe = unpack_from('<I',old,60)[0]
    rva,n = unpack_from('<II',old,pe+24+96+5*8)
    assert rva == 31141888
    pos = 8707072
    while pos < 8707072+n:
        page,size = unpack_from('<II',old,pos)
        assert 8<=size<=n and size%2==0
        for entry, in iter_unpack('<H',old[pos+8:pos+size]):
            if entry>>12:
                assert not start-3<=0x400000+page+(entry & 4095)<end
        pos+=size
    assert pos == 8707072+n

    code=bytearray()
    labels={'other':end}
    links=[]
    def emit(h):
        code.extend(bytes.fromhex(h))
    def label(name):
        labels[name]=start+len(code)
    def rel(h,target,length=1):
        emit(h)
        links.append((len(code),target,length))
        code.extend(bytes(length))
    def call(addr):
        rel('e8',addr,4)
    def limit(ticks):
        emit('b8')
        code.extend(pack('<I',ticks))

    # Same entry as stock. ESI = room service, EDI will point to the phase and timer fields.
    # Preserve phase 4 / 7 success, rejection, cancellation and cleanup paths.
    emit('8dbe64070000 8b0f 83f902')
    rel('74','lobby')
    emit('83f903')
    rel('0f85','other',4)
    emit('ff4704')                 # waiting for the host's 0x31 reply
    limit(HOST_TICKS)
    rel('e9','check',4)

    label('lobby')
    emit('ff4704')
    call(0x6685c0)
    emit('89c1')
    call(0x963810)                       # game polls asynchronous lobby status
    emit('85c0')
    rel('74','prepare')
    emit('83f864')
    rel('0f8d','error',4)                # explicit failure still exits promptly
    rel('eb','lobby_wait')
    label('prepare')
    call(0x6685c0)
    emit('89c1')
    call(0x963590)                       # destination in EDX:EAX
    emit('8945f0 8955f4')
    emit('31c9 894df8 894dfc 894de4')    # initialize unused fields
    emit('b10a')                         # unchanged for other entry modes
    emit('83be2004000001')               # room list is 1, direct ID 2, other 0
    rel('75','queue')
    emit('09d0')                         # do not queue a zero address
    rel('74','lobby_wait')
    emit('83670400')               # independent host timer
    emit('b1'+bytes([RETRY_TICKS]).hex())
    label('queue')
    emit('8b4508 c745e010003000')         # same 16-byte join request
    # The original 0x8c2d50 accessor is just mov eax,ecx / ret.
    emit('0568020000 8b10 8955e8 8b5004 8955ec')
    emit('8d45f0 50 8d45e0 50 51 6a08')
    call(0x415a00)
    emit('89c1')
    call(0x415e20)                       # standard retry slot 8
    emit('ff07')                        # phase 2 -> phase 3
    rel('eb','pending')

    label('lobby_wait')
    limit(LOBBY_TICKS)
    label('check')
    emit('83be2004000001')
    rel('74','compare')
    limit(300)                           # original combined limit for other modes
    label('compare')
    emit('394704')
    rel('7e','pending')
    label('error')
    emit('6a07 8f07')
    label('pending')
    emit('5f 6a9c 58 5e 89ec 5d c20400')

    assert len(code)<=end-start
    for i,target,n in links:
        address=labels.get(target,target)
        code[i:i+n]=(address-start-i-n).to_bytes(n,'little',signed=True)
    patched = old[:offset]+code.ljust(end-start,b'\x90')+old[offset+end-start:]
    assert len(old)==len(patched)
    return patched


def build(source):
    """只生成已确认的最终版。所有变换在内存中完成。"""
    if not __debug__:
        raise ValueError("请用普通模式运行，不要使用 Python -O 或 -OO。")
    data = battle(source)
    data = spectator(data)
    data = order_sync(data)
    check(data, ORDER, "order")
    data = room_join(data)
    check(data, FINAL, "final")
    return data


def main():
    parser = ArgumentParser(description="BBTAG_orig.exe 最终版联机补丁离线构建")
    parser.add_argument("backup", type=Path, help="首次备份 BBTAG_Sync/BBTAG_orig.exe.bak")
    parser.add_argument("--compare", type=Path, help="逐字节核对指定的成品 EXE")
    parser.add_argument("--output", type=Path, help="另存为新文件，拒绝覆盖")
    args = parser.parse_args()
    try:
        result = build(args.backup.read_bytes())
        print(f"BBTAG_orig.exe  {len(result)} bytes  SHA-256 {sha256(result).hexdigest()}")
        if args.compare:
            if result != args.compare.read_bytes():
                raise ValueError(f"文件不同：{args.compare}")
            print(f"逐字节一致：{args.compare}")
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("xb") as stream:
                stream.write(result)
            print(f"已生成：{args.output}")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

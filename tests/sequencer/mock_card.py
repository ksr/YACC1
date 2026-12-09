#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""mock_card.py - a fake Sequencer4 in download mode on a pseudo-terminal, for testing tools/ucode_send.py.

  mock_card.py OUTFILE [II POS CHAR]
                            prints the pty's slave path on the first stdout line, then speaks the card's protocol:
                            '>>' prompt, '%' cc ii + 512 hex byte values per instruction, '!' ends the download.
                            The received image is written to OUTFILE as 256 lines (instruction number: hex bytes,
                            '-' for an instruction never written), then the process exits.

Like Sequencer4 from 2026-12-08, it checks each record before writing it: the 512 data bytes must add up (mod 256)
to the checksum cc, or the card stops with FAULT 7; a character that is not a hex digit stops it with FAULT 5. A
stopped card sends no more prompts: the mock writes "FAULT n" as the last line of OUTFILE and waits to be killed.
II POS CHAR (hex instruction number, data-digit position 0-1023, one character) changes that character of that
record as it arrives, as a noisy line would.
"""
import os, sys, pty, tty, select, time


def rd(fd, n):
    b = b""
    while len(b) < n:
        c = os.read(fd, n - len(b))
        if not c: raise EOFError
        b += c
    return b


def fault(out, image, code, why, m):
    with open(out, "w") as f:
        for i in range(256): f.write("%02X: %s\n" % (i, image[i].hex() if image[i] is not None else "-"))
        f.write("FAULT %d\n" % code)
    sys.stderr.write("mock_card: %s: FAULT %d\n" % (why, code))
    end = time.time() + 120                              # stopped, as the card is: no prompt, until killed; what
    while time.time() < end:                             # arrives is read and dropped, as a UART does (a pty left
        if select.select([m], [], [], 1)[0]:             # unread fills up and blocks the sender's write)
            try: os.read(m, 4096)
            except OSError: break
    sys.exit(1)


def main():
    out = sys.argv[1]
    bad = (int(sys.argv[2], 16), int(sys.argv[3]), sys.argv[4].encode()) if len(sys.argv) > 4 else None
    m, s = pty.openpty(); tty.setraw(m)
    print(os.ttyname(s)); sys.stdout.flush()
    image = [None] * 256
    while True:
        while True:                                      # the prompt, repeated until the host answers: the sender
            os.write(m, b">>\r\n")                        # opens its side after this process started, and a pty
            if select.select([m], [], [], 0.3)[0]: break   # drops what was written before the slave was opened
        c = rd(m, 1)
        if c == b"!": break
        if c != b"%": fault(out, image, 5, "unexpected char %r" % c, m)
        head = rd(m, 4)
        try: cc = int(head[:2], 16); ins = int(head[2:], 16)
        except ValueError: fault(out, image, 5, "not a hex digit in %r" % head, m)
        data = bytearray(); k = 0
        def digit():
            nonlocal k
            ch = rd(m, 1)
            if bad and bad[0] == ins and bad[1] == k: ch = bad[2]
            k += 1
            return ch
        while len(data) < 512:
            h = digit()
            if h == b"Z": data += b"\0" * (512 - len(data)); break
            l = digit()
            if not all(x in b"0123456789ABCDEFabcdef" for x in (h, l)):
                fault(out, image, 5, "record %02X: not a hex digit %r" % (ins, h + l), m)
            data.append(int(h + l, 16))
        if sum(data) & 0xFF != cc: fault(out, image, 7, "record %02X: checksum %02X, data adds to %02X" % (ins, cc, sum(data) & 0xFF), m)
        image[ins] = bytes(data)
    with open(out, "w") as f:
        for i in range(256): f.write("%02X: %s\n" % (i, image[i].hex() if image[i] is not None else "-"))


if __name__ == "__main__":
    main()

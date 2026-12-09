/*
 * Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026
 */

// download_host.cpp - the sequencer card's download code (embedded/sequencer-card/sequencer4/download.ino) compiled on
// the Mac, with stand-ins for the Arduino calls it makes, so tests/sequencer/run.py can feed it records.
//
// stdin: the bytes the sender would put on the serial line. stdout, one line each:
//   PROMPT              the card's ">>" before each record
//   WRITE ii <hex>      writeCodeToROM: instruction ii and its 512 bytes, as the EEPROM would get them
//   END                 the '!' end mark: the download is over
//   FAULT n             doError: the card stops, FAULT blinking n (it never returns)
//   EOF                 the input ran out while the card was still reading
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef bool boolean;
typedef unsigned char byte;
#define INSTRUCTION_SIZE 512
#define READY 1
#define LOADING 2

struct String { String(const char *) {} };
struct SerialPort {
  int next = -2;
  int available() {
    if (next == -2) next = getchar();
    if (next == EOF) { printf("EOF\n"); exit(0); }
    return 1;
  }
  int read() { available(); int c = next; next = -2; return c; }
  void println(const char *s) { if (!strcmp(s, ">>")) printf("PROMPT\n"); }
} Serial;

void delay(unsigned long) {}
void flashLed(int) {}
void doError(String, int code) { printf("FAULT %d\n", code); exit(0); }
void writeCodeToROM(unsigned char ins, unsigned char *data) {
  printf("WRITE %02X ", ins);
  for (int i = 0; i < INSTRUCTION_SIZE; i++) printf("%02X", data[i]);
  printf("\n");
}

// the Arduino IDE writes these prototypes itself
void sendReadyPrompt();
void downloadInstruction();
boolean waitInstructionBegin();
unsigned char getChecksum();
unsigned char getInstructionNumber();
unsigned char getCode(unsigned char *data);
unsigned int readHexNumber();
unsigned char convertAsciiToNum(char cHigh, char cLow);
unsigned char converCharToInt(char c);

#include "../../embedded/sequencer-card/sequencer4/download.ino"

int main() {
  // as Sequencer4.ino's download mode: records until the '!' end mark
  while (waitInstructionBegin()) downloadInstruction();
  printf("END\n");
  return 0;
}

# ల్యాబ్ 3 — Ghidra లో Raw Cortex-M Firmware

**Module:** 3 · **సమయం:** 3 గంటలు · **Input:** ల్యాబ్ 2 భాగం C నుంచి `fw.bin`, లేదా కింది target build చేయండి

## డయాగ్రమ్: ల్యాబ్ ప్రవాహం

```mermaid
flowchart LR
    A[సహచరుడి app.bin] --> B[MCU గుర్తించడం<br/>vector table + peripherals]
    B --> C[Ghidra raw import<br/>base, RAM, SVD]
    C --> D[Reset_Handler → main]
    D --> E[UART RX routine<br/>USARTx DR చదవడం]
    E --> F[Input buffer → పోలిక]
    F --> G[రెండు passwords కనుగొనడం]
    F --> H[Branch patch<br/>bne ↔ beq]
    H --> I([Flash చేసి bypass నిరూపించండి])
```

## "రహస్యం" ఉన్న target తయారు చేయండి
UART ద్వారా password చదివి, సరైనదైతే LED toggle చేసి `ACCESS GRANTED` అని print చేసే చిన్న STM32 (లేదా ఏదైనా Cortex-M) program రాయండి.
దానికి ఒక దాచిన "service" password కూడా జోడించండి. `-O2` తో build చేసి, strip చేసి
(`arm-none-eabi-objcopy -O binary app.elf app.bin`), **`app.bin` మాత్రమే** ల్యాబ్ సహచరుడికి ఇవ్వండి. Binaries మార్చుకోండి.

## పనులు (సహచరుడి binary పై)
1. **Binary నుంచే MCU గుర్తించండి:** మొదటి SP విలువ, vector table పరిమాణం, వాడిన peripheral చిరునామాలు (ఉదా: `0x40013800` = STM32F1 లో USART1). మీ తర్కం రాయండి.
2. **సరిగ్గా load చేయండి:** Raw Binary, `ARM:LE:32:Cortex`, base `0x08000000`. RAM, peripheral memory blocks జోడించండి. SVD-Loader తో SVD పెట్టండి.
3. Vector table entry 1 ద్వారా **`Reset_Handler` కనుగొని**, `main` వరకు అనుసరించండి.
4. **UART receive routine కనుగొనండి** (`USARTx->DR` నుంచి చదువుతుంది), input buffer ఎక్కడికి వెళ్తుందో గమనించండి.
5. దాచినదానితో సహా **రెండు passwords కనుగొనండి**.
6. **Patch చేయండి:** పోలిక branch ను తిప్పండి (Ghidra: Patch Instruction, ఉదా: `bne` → `beq`), binary export చేసి flash చేసి, ఏ password అయినా పనిచేస్తుందని చూపండి.

## ఆలోచించాల్సిన ప్రశ్నలు
- ఏ దశను secure boot (Module 5) ఆపి ఉండేది?
- ఏ దశను RDP (Module 2) ఆపి ఉండేది, glitching చేసే attacker (Module 6) ముందు ఎంతసేపు?
- దాచిన password, PBX backdoor మరియు TCP-32764 లాగా ఎలా ఉంది?

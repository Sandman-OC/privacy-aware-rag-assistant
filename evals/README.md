# Ten-question answer test

Ten made-up questions, scored by [Promptfoo](https://www.promptfoo.dev/). Each one goes through the whole assistant in this checkout: its privacy check, its search over the three fictional documents, and a local Ollama model that writes the answer.

## Result

**9 of 10 passed.** Each question was then asked ten more times: questions 1 to 9 passed every time, and question 10 failed every time.

Question 10 asks "Can I change an elective in the Learner Portal?". The privacy check treats two capitalised words in a row as a person's name, so it reads "Learner Portal" as a name and refuses to answer. The fault is in the assistant, not the model. It has not been fixed, so the test still fails.

### The model used

The local name `gemma4-26b-heretic` stands for the Q4_K_M file of [gemma-4-26B-A4B-it-ultra-uncensored-heretic](https://huggingface.co/llmfan46/gemma-4-26B-A4B-it-ultra-uncensored-heretic-GGUF), a community-modified version of Google's [Gemma 4 26B A4B](https://huggingface.co/google/gemma-4-26B-A4B-it). It is not Google's release.

Its maker calls it "decensored": it was altered with a tool named [Heretic](https://github.com/p-e-w/heretic) so that it refuses fewer requests. The maker reports refusals falling from 100 of 100 test prompts to 3 of 100, and a small loss on general knowledge questions (MMLU, 82.48% to 79.99%). Those are the maker's figures and were not checked here.

This test does not show how Google's original model would score.

### What the score cannot show

- Ten questions are a quick check, not an accuracy figure.
- Only one model was tested. Another model can answer differently.
- The three documents are so short that the assistant hands all of them to the model every time. The test therefore does not show whether its search picks the right passage.
- The rules look for words. They can miss a wrong statement elsewhere in an answer.

## Run it

The script is for Windows only. There are no tested steps for macOS or Linux.

You need:

- Node.js 24.15 or newer
- [Ollama](https://ollama.com/), open, with a model already downloaded
- the `.venv` folder from step 2 of [Run the project](../README.md#run-the-project)

Double-click `run-test.cmd` and type the name of the model to test, or use a terminal in this folder:

```powershell
.\run-test.cmd -Model phi3:mini             # the ten questions
.\run-test.cmd -Model phi3:mini -Repeat 5   # each question five times
.\run-test.cmd view                         # browse and compare past runs
```

The window lists each question, the answer to expect, and the real answer marked PASS or FAIL. A copy is saved in `results/`; open the newest `.html` file to read it again. The first run also downloads Promptfoo and two small search models.

Large models need a lot of free memory: the 17 GB model above needed about 15 GB free on a PC with 32 GB. The script checks first and stops if there is not enough. It unloads the model when the test ends.

## Read a result

- **PASS**: the answer met every rule written for that question.
- **FAIL**: it broke at least one. Read the answer beside the expected one, because the fault can be in the assistant or in the rule. The answer "Generation failed" means Ollama stopped or took longer than the assistant's two-minute limit.
- **ERROR**: the test itself broke, so that question says nothing about the assistant.

## Change the questions

They are in `promptfooconfig.yaml`. Copy a block, then change `question`, `expected` and the rules under `assert`. `expected` is a note for the reader; only the rules decide the score. `icontains` means the answer must contain those words, in capitals or not. `not-icontains` means it must not.

Write the expected answer before you see the real one, and use only made-up details.

## Privacy

`run-test.ps1` turns off Promptfoo's usage data, update checks, sharing and hosted features before starting it. Promptfoo 0.128.0 still sends one short message saying usage data is off, so the script also blocks internet access for Promptfoo and the assistant while the questions run. Questions, answers and scores stay in this folder, outside version control. Start Promptfoo through the script, because running it directly skips all of this.

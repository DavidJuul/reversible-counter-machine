"""Assembler for a structured reversible 3-register counter machine.

Usage: Assembler3.py assembly_file [output_file]

Creates an interpreter written in the reversible programming language Janus
with instructions for a user-supplied assembly program.
"""


import os
import sys


def main(assembly_file, output_file):
    """Transpile the given assembly into an interpreter written in Janus in the
    given output file.
    """
    # Assemble the given file.
    with open(assembly_file) as file:
        program, pc_max = assemble(file.read())

    # Build the output with the interpreter and assembled program.
    output = interpreter(pc_max)
    output += program

    # Write the output.
    with open(output_file, "w") as file:
        file.write(output)


def assemble(source):
    """Assemble the given assembly source into Janus instructions."""
    # Keep all non-empty and non-comment lines as instructions.
    instructions = []
    for line in source.split('\n'):
        line = line.split('//')[0].strip()
        if not line:
            continue
        instructions.append(line)

    ops = []
    control_stack = []

    # Prepare for outputting the Janus-encoded instructions in a procedure.
    output = ["procedure load",
              "  // Assembled operation codes and arguments for the program."]

    # Decode all instructions as operations with registers and offsets.
    for pc, instruction in enumerate(instructions):
        parts = instruction.split()

        # Decode the operation code.
        op = parts[0].upper()

        # Decode the register.
        if len(parts) > 1:
            reg_map = {"RA": 0, "RB": 1, "RC": 2}
            reg = reg_map[parts[1].upper()]
        else:
            reg = 0

        ops.append({"op": op, "reg": reg, "offset": 0})

        # Track control flow operations on the control stack.
        if op == "IF":
            control_stack.append(("IF", pc))
        elif op == "FI":
            if not control_stack or control_stack[-1][0] != "IF":
                raise ValueError(f"Unmatched FI at PC {pc}.")
            # Adjust to the correct positive offset for both the IF and FI.
            _, if_pc = control_stack.pop()
            ops[if_pc]["offset"] = pc - if_pc
            ops[pc]["offset"] = pc - if_pc
        elif op == "FROM":
            control_stack.append(("FROM", pc))
        elif op == "LOOP":
            if not control_stack or control_stack[-1][0] != "FROM":
                raise ValueError(f"Unmatched LOOP at PC {pc}.")
            # Adjust to the correct negative offset for both the FROM and LOOP.
            _, from_pc = control_stack.pop()
            ops[from_pc]["offset"] = from_pc - pc
            ops[pc]["offset"] = from_pc - pc
        elif op not in ["HALT", "INC", "DEC"]:
            raise ValueError(f"Unknown instruction at PC {pc}: {instruction}")

    if control_stack:
        raise ValueError(f"Unclosed blocks at EOF: {control_stack}")

    # Output the Janus-encoding of each instruction.
    for pc, op in enumerate(ops):
        op_map = {"HALT": 0, "INC": 1, "DEC": 2, "IF": 3, "FI": 4, "FROM": 5,
                  "LOOP": 6}
        output.append(f"  op[{pc}] += {op_map[op["op"]]}")
        if op["reg"] > 0:
            output.append(f"  op_reg[{pc}] += {op["reg"]}")
        if op["op"] in ["IF", "FI", "FROM", "LOOP"]:
            output.append(f"  op_offset[{pc}] += {op["offset"]}")

    # An empty program should just contain the single HALT instruction (encoded
    # as 0 and thus auto-initialized).
    if not instructions:
        pc = -1
        output.append("  skip")

    return ("\n".join(output), pc + 1)

def interpreter(pc_max):
    """Return the Janus interpreter."""
    return f"""\
// Interpreter for a structured reversible 3-register counter machine,
// with assembled instructions for a user program.

pc              // Program counter
ra              // Register A
rb              // Register B
rc              // Register C
op[{pc_max + 1:04}]        // Operation codes, i.e., the sequence of instructions
op_reg[{pc_max + 1:04}]    // Register indices for each operation
op_offset[{pc_max + 1:04}] // Jump offsets for each operation

procedure main
  // Load the program.
  call load

  // Evaluate forward.
  // ra += 0
  // rb += 0
  // rc += 0
  call run

  // And/or optionally use the following for backward evaluation.
  // pc += 0
  // ra += 0
  // rb += 0
  // rc += 0
  // uncall run

procedure run
  // Step through the program.
  from pc = 0
  loop
    // Always increment pc, which just skips a jump target if we jumped to it.
    call step
    pc += 1
  until op[pc] = 0             // HALT

procedure step
  if op[pc] = 1 then           // INC
    // Increment the corresponding register.
    if op_reg[pc] = 0
    then ra += 1
    else
      if op_reg[pc] = 1
      then rb += 1
      else rc += 1
      fi op_reg[pc] = 1
    fi op_reg[pc] = 0
  else
    if op[pc] = 2 then         // DEC
      // Do not allow registers to go negative.
      if op_reg[pc] = 0
      then
        if ra > 0
        then ra -= 1
        else if true then skip fi false // Assert false
        fi ra >= 0
      else
        if op_reg[pc] = 1
        then
          if rb > 0
          then rb -= 1
          else if true then skip fi false // Assert false
          fi rb >= 0
        else
          if rc > 0
          then rc -= 1
          else if true then skip fi false // Assert false
          fi rc >= 0
        fi op_reg[pc] = 1
      fi op_reg[pc] = 0
    else
      if op[pc] = 3 then       // IF
        // Jump if the corresponding register is 0 and the offset is positive.
        if op_reg[pc] = 0 then
          if ra = 0
          then
            if op_offset[pc] > 0
            then pc += op_offset[pc]
            fi op_offset[pc] > 0
          else skip
          fi ra = 0
        else
          if op_reg[pc] = 1 then
            if rb = 0
            then
              if op_offset[pc] > 0
              then pc += op_offset[pc]
              fi op_offset[pc] > 0
            else skip
            fi rb = 0
          else
            if rc = 0
            then
              if op_offset[pc] > 0
              then pc += op_offset[pc]
              fi op_offset[pc] > 0
            else skip
            fi rc = 0
          // Choose the branch of the IF's corresponding register since its
          // value should match the FI's corresponding register anyway.
          fi (op[pc] = 3 && op_reg[pc] = 1)
             || (op[pc] = 4 && op_reg[pc - op_offset[pc]] = 1)
        fi (op[pc] = 3 && op_reg[pc] = 0)
           || (op[pc] = 4 && op_reg[pc - op_offset[pc]] = 0)
      else
        if op[pc] = 4 then     // FI
          // FI jumps in reverse are handled by reversing IF.
          skip
        else
          if op[pc] = 5 then // FROM
            // FROM jumps in reverse are handled by reversing LOOP.
            skip
          else
            if op[pc] = 6 then   // LOOP
              if op_reg[pc] = 0 then
                if ra != 0
                then
                  if op_offset[pc] < 0
                  then pc += op_offset[pc]
                  fi op_offset[pc] < 0
                else skip
                fi ra != 0
              else
                if op_reg[pc] = 1 then
                  if rb != 0
                  then
                    if op_offset[pc] < 0
                    then pc += op_offset[pc]
                    fi op_offset[pc] < 0
                  else skip
                  fi rb != 0
                else
                  if rc != 0
                  then
                    if op_offset[pc] < 0
                    then pc += op_offset[pc]
                    fi op_offset[pc] < 0
                  else skip
                  fi rc != 0
                // Choose the branch of the LOOP's corresponding register since
                // its value should match the FROM's corresponding register.
                fi (op[pc] = 6 && op_reg[pc] = 1)
                  || (op[pc] = 5 && op_reg[pc - op_offset[pc]] = 1)
              fi (op[pc] = 6 && op_reg[pc] = 0)
                || (op[pc] = 5 && op_reg[pc - op_offset[pc]] = 0)
            // Reverse LOOP if we arrived sequentially so its register is zero,
            // or if we left via a jump so the FROM's register is nonzero.
            fi (op[pc] = 6 && op_reg[pc] = 0 && ra = 0)
                || (op[pc] = 6 && op_reg[pc] = 1 && rb = 0)
                || (op[pc] = 6 && op_reg[pc] = 2 && rc = 0)
                || (op[pc] = 5 && op_reg[pc] = 0 && ra != 0)
                || (op[pc] = 5 && op_reg[pc] = 1 && rb != 0)
                || (op[pc] = 5 && op_reg[pc] = 2 && rc != 0)
          // Only allow sequential FROM if its register is zero.
          fi (op[pc] = 5 && op_reg[pc] = 0 && ra = 0)
            || (op[pc] = 5 && op_reg[pc] = 1 && rb = 0)
            || (op[pc] = 5 && op_reg[pc] = 2 && rc = 0)
        // Only allow sequential FI if its register is nonzero.
        fi (op[pc] = 4 && op_reg[pc] = 0 && ra != 0)
           || (op[pc] = 4 && op_reg[pc] = 1 && rb != 0)
           || (op[pc] = 4 && op_reg[pc] = 2 && rc != 0)
      // Reverse IF if we arrived sequentially so its register is nonzero,
      // or if we left via a jump so the FI's register is zero.
      fi (op[pc] = 3 && op_reg[pc] = 0 && ra != 0)
         || (op[pc] = 3 && op_reg[pc] = 1 && rb != 0)
         || (op[pc] = 3 && op_reg[pc] = 2 && rc != 0)
         || (op[pc] = 4 && op_reg[pc] = 0 && ra = 0)
         || (op[pc] = 4 && op_reg[pc] = 1 && rb = 0)
         || (op[pc] = 4 && op_reg[pc] = 2 && rc = 0)
    fi op[pc] = 2              // DEC
  fi op[pc] = 1                // INC

"""


if __name__ == "__main__":
    # Ensure correct arguments are given.
    if len(sys.argv) != 2 and len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} assembly_file [output_file]")
        sys.exit()

    # Default to outputting the Janus interpreter in a ".ja" file.
    _assembly_file = sys.argv[1]
    if len(sys.argv) == 3:
        _output_file = sys.argv[2]
    else:
        _output_file = os.path.splitext(sys.argv[1])[0] + ".ja"

    main(_assembly_file, _output_file)

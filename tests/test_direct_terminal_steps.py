import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import labforge


class DirectTerminalTests(unittest.TestCase):
    def test_compilation_and_program_run_directly_without_python_wrapper(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            (root/'programa.c').write_text('#include <stdio.h>\nint main(void){puts("resultado=2");return 0;}\n')
            steps=[{'command':'gcc -Wall -Wextra programa.c -o programa','expected_exit_codes':[0]},
                   {'command':'./programa','expected_exit_codes':[0]}]
            marker,log,status=root/'exit',root/'execution.log',root/'steps.status'
            script=root/'session.fish'
            script.write_text(labforge.capture_runner('gcc -Wall -Wextra programa.c -o programa; and ./programa',
                root,log,marker,steps=steps,status_path=status))
            env=os.environ.copy();env['TERM']='xterm-256color'
            result=subprocess.run(['fish','--login','--interactive','-c','source '+labforge.fish_quote(script)],
                                  env=env,capture_output=True,text=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(marker.read_text(),'0')
            self.assertIn('gcc -Wall -Wextra programa.c -o programa',result.stdout)
            self.assertIn('./programa',result.stdout)
            self.assertIn('resultado=2',log.read_text())
            self.assertNotIn('python',result.stdout.lower())
            self.assertEqual(len(status.read_text().splitlines()),2)

    def test_allowed_nonzero_keeps_actual_exit_code_and_stops_unexpected_failures(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            marker,log,status=root/'exit',root/'execution.log',root/'steps.status'
            steps=[{'command':'false','expected_exit_codes':[1]},
                   {'command':'sh -c "exit 7"','expected_exit_codes':[0]},
                   {'command':'touch should-not-exist','expected_exit_codes':[0]}]
            script=root/'session.fish'
            script.write_text(labforge.capture_runner('observacion',root,log,marker,steps=steps,status_path=status))
            result=subprocess.run(['fish','--no-config','--interactive','-c','function fish_prompt; printf "test> "; end; source '+labforge.fish_quote(script)],capture_output=True,text=True,timeout=10)
            self.assertEqual(marker.read_text(),'7')
            self.assertEqual(len(status.read_text().splitlines()),2)
            self.assertFalse((root/'should-not-exist').exists())


    def test_timeout_is_expected_only_for_bounded_program_step(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            steps=[{'command':'timeout --signal=INT --kill-after=1s 0.1s sleep 10','expected_exit_codes':[124]},
                   {'command':'printf "observacion terminada\\n"','expected_exit_codes':[0]}]
            marker,log,status=root/'exit',root/'execution.log',root/'steps.status'
            script=root/'session.fish'
            script.write_text(labforge.capture_runner('bounded',root,log,marker,steps=steps,status_path=status))
            result=subprocess.run(['fish','--no-config','--interactive','-c','source '+labforge.fish_quote(script)],capture_output=True,text=True,timeout=5)
            self.assertEqual(marker.read_text(),'0')
            observed=labforge.read_step_results(status,steps)
            self.assertEqual([r['exit_code'] for r in observed],[124,0])
            self.assertIn('observacion terminada',log.read_text())

    def test_configured_task_runs_native_steps_and_records_them(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'demo.c').write_text('#include <stdio.h>\nint main(void){puts("resultado=2");return 0;}\n')
            compile_cmd, run_cmd = 'gcc -Wall -Wextra demo.c -o demo', './demo'
            task = {'id': 'e01', 'command': f'{compile_cmd}; and {run_cmd}', 'capture': False,
                    'steps': [{'command': cmd, 'expected_exit_codes': [0]} for cmd in (compile_cmd, run_cmd)],
                    'artifacts': ['demo']}
            config=root/'lab.json5';labforge.save(config,{'workflow':{'tasks':[task]}})
            labforge.run_task(config,'e01')
            record=labforge.load(root/'evidencias/e01.json')
            self.assertIsNone(record['terminal'])
            self.assertEqual(record['captures'],[])
            self.assertEqual([r['exit_code'] for r in record['observed_steps']],[0,0])
            self.assertIn('resultado=2',(root/record['log']).read_text())
            self.assertNotIn('python',record['command'])
            errors,_=labforge.validate(labforge.load(config),root)
            self.assertEqual(errors,[])


if __name__=='__main__':unittest.main()

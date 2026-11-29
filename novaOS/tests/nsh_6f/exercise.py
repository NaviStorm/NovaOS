"""Observe the command result after ENTER; a typed command is not execution evidence."""
import re
import os
import select
import time
from volume import require

class Commands:
    def __init__(self,console,input_text):
        self.c=console
        self.type=input_text
        self.samples=[]
    def run(self,command,expected=None,timeout=45):
        self.type(command)
        end=time.monotonic()+3
        while select.select([self.c.s],[],[],.025)[0]:
            data=self.c.s.recv(65536)
            require(data and time.monotonic()<end,"command boundary")
            self.c.log.extend(data)
        pos=len(self.c.log)
        start=time.monotonic_ns()
        self.type("\n")
        self.c.until(b"\r\n",pos)
        pos=self.c.log.index(b"\r\n",pos)+2
        self.c.until(b"nsh> ",pos,timeout=timeout)
        out=bytes(self.c.log[pos:self.c.log.index(b"nsh> ",pos)])
        # Periodic supervisor notices on the synthetic UART can interleave with application output.
        for pattern in (rb"DEBUG pid=\d+ TMP retrait confirme\r\n",rb"TMP retrait instance=\d+ statut=0\r\n"):
            out=re.sub(pattern,b"",out)
        if expected is not None:
            require(expected.encode() in out,f"{command!r}: {out[-280:]!r}")
        sample={"command":command}
        if not os.getenv("NOVA6F_EXTERNAL_VM_ROOT"):
            sample["enter_prompt_ms"]=round((time.monotonic_ns()-start)/1e6,3)
        self.samples.append(sample)
        return out
    def success(self,cmd,expected=None):
        out=self.run(cmd,expected)
        code=self.status()
        require(code==0,f"{cmd!r}: exit {code}")
        return out
    def status(self):
        result=self.run("echo $?")
        status,=re.findall(rb"(?:^|\r\n)([0-9]+)\r\n",result)
        return int(status)

    def large(self,q,reboot):
        def device_stats():
            data,=[item["stats"] for item in q.call("query-blockstats") if item.get("device")=="data6f"]
            fields=("rd_operations","wr_operations","flush_operations","rd_bytes","wr_bytes",
                    "rd_total_time_ns","wr_total_time_ns","flush_total_time_ns")
            return {k:data[k] for k in fields}
        workload=[("wc -c copy","4194304")] if reboot else [("wc -c /f4194304","4194304"),("cp /f4194304 copy",None)]
        rows=[]
        for cmd,witness in workload:
            before=device_stats()
            self.run(cmd,witness,timeout=150)
            ms=self.samples[-1]["enter_prompt_ms"]
            after=device_stats()
            require(self.status()==0,"failed large-file command")
            rows.append(dict(command=cmd,bytes=4<<20,elapsed_ms=ms,logical_MiB_s=round(4000/ms,4),
                             device_delta={k:after[k]-before[k] for k in after}))
        return rows

    def fill(self,volume_bytes,reboot):
        if reboot:
            self.success("df","Available_blocks")
            out=self.run("cat trace")
            status=self.status()
            require(status in (0,23) and (status!=0 or b"persistant" in out),"read after full volume")
            return {"read_after_remount":status}
        self.success("cp /marque trace")
        for number in range(1,volume_bytes//65536+3):
            self.run(f"cp /charge bloc{number}")
            code=self.status()
            if code==0:
                continue
            require(code==23 and number>1,f"expected full P9 volume, got {code} at copy {number}")
            self.run(f"rm bloc{number-1}")
            remove=self.status()
            require(remove in (0,23),"unexpected removal outcome")
            self.run("touch reprise")
            create=self.status()
            require(create in (0,23),"unexpected allocation outcome")
            return {"copies_before_full":number-1,"status":code,"remove_status":remove,
                    "create_status":create,"space_recovered":remove==0 and create==0}
        raise ValueError("volume saturation was not demonstrated")

    def stat_latency(self):
        require(not os.getenv("NOVA6F_EXTERNAL_VM_ROOT"),"exclusive latency measurement")
        self.success("df","Available_blocks")
        samples=[]
        for _ in range(64):
            self.run("df","Available_blocks")
            samples.append(self.samples[-1]["enter_prompt_ms"])
        require(self.status()==0,"df status")
        return samples

    def manuals(self):
        commands = ("pwd","cd","ls","cat","head","tail","touch","mkdir","cp","mv","rm","rmdir","df","nsh","wc")
        for lang, usage in (("fr","Syntaxe :"),("en","Usage:")):
            self.success("export LANG="+lang)
            for name in commands:
                self.success("man "+name,usage)
                self.success(name+" --help",usage)
                self.success(name+" --version","0.20.0")

    def workload(self,reboot):
        if reboot:
            self.success("cat trace","persistant")
            self.success("wc -c binaire", "16")
            self.success("cat texte","café")
            return
        for cmd,expect in [("export LANG=en",None),("df","Available_blocks"),("ls --help","Usage:"),("man ls","List accessible entries."),
                           ("export LANG=fr",None),("df","Blocs_disponibles"),("df --help","Syntaxe :"),("df --version","nsh"),("ls --help","Syntaxe :"),("man ls","Lister les entrées accessibles."),
                           ("ls --version","nova-cli 0.20.0"),("export LANG=en",None),("pwd","/\r\n"),("cd doc\t",None),("pwd","/documents\r\n"),("cd /",None),
                           ("ls -l documents","exemple.txt"),("head -n1 /documents/exemple.txt","NovaOS"),
                           ("tail -n1 /lignes","fin"),("cat /documents/exemple.txt | wc -l","1"),
                           ("mkdir temp",None),("cd temp",None),("touch vide",None),
                           ("cp /documents/exemple.txt local",None),("cat local","NovaOS"),
                           ("mv local texte",None),("ls","texte"),("rm texte",None),("rm vide",None),
                           ("cd /",None),("rmdir temp",None),("cp /controle binaire",None),
                           ("cp /accent texte",None),("cat texte","café"),("nsh examen.nsh","script-6f"),
                           ("cp /marque trace",None),("cat trace","persistant")]:
            out=self.success(cmd,expect)
            if cmd=="df":
                match=re.search(rb"NovaFS (\d+) (\d+) (\d+)\r\n",out)
                require(match and int(match[1])==4096 and 0<int(match[3])<=int(match[2]),"invalid mounted P9 accounting")
        self.run("df /other","error: invalid argument (3)")
        require(self.status()==3,"English file session error")
        self.success("export LANG=fr")
        self.run("df /other","erreur : argument invalide (3)")
        require(self.status()==3,"French file session error")
        self.success("export LANG=en")
        error=self.run("ls --private-6f")
        require(b"private-6f" not in error,"focused error echoed rejected value")
        require(self.status()!=0,"invalid option admitted")
        for cmd in ("df /other","touch ../interdit","cat /inexistant","find /","grep motif trace","echo test > interdit"):
            self.run(cmd)
            out=self.run("echo $?")
            require(re.search(rb"(?:^|\r\n)[1-9][0-9]*\r\n",out) is not None,
                    f"missing refusal for {cmd!r}: {out!r}")
        self.success("! test -e interdit")

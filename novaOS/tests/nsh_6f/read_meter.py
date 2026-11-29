"""Verify both directions, actual role identities and disk completions for one durable save."""
import json
import re
from volume import require

def parse(text,row):
    m=re.search(r"BLOC chaine novaFS=(\d+) bloc=(\d+) pilote=(\d+) client=(\d+)",text)
    require(m is not None,"missing block service roles")
    fs,relay,disk,shell=map(int,m.groups())
    editor,=map(int,re.findall(r"CLI spawn image=14 pid=(\d+)",text))
    roles=[relay,fs,disk,shell,editor]
    readings=re.findall(r"SAVE from=(\d+) vers=(\[[^\n]+\])",text)
    require(len(set(roles))==5 and [int(p) for p,_ in readings]==roles,"ambiguous actor matrix")
    matrix=[json.loads(v) for _,v in readings]
    require(all(len(r)==5 for r in matrix),"short IPC row")
    pairs={(0,1):"fs_block",(0,2):"block_driver",(1,3):"shell_fs",(3,4):"editor_shell"}
    counts={}
    for i,r in enumerate(matrix):
        require(r[i]==0,"self message")
        for j in range(i+1,5):
            require(r[j]==matrix[j][i],"asymmetric IPC pair")
            if (i,j) in pairs:counts[pairs[i,j]]=r[j]
            else:require(r[j]==0,"unattributed IPC pair")
    end,=re.findall(r"SAVE duree=([^\n]+)",text)
    fields={k:int(v) for k,v in re.findall(r"(\w+)=(\d+)","duree="+end)}
    require(fields["autres"]==0 and len(counts)==4,"unattributed IPC or missing pair")
    hw,=re.findall(r"SAVE phases=\[[^\]]+\] bloc=(\[[^\]]+\])",text)
    ops=json.loads(hw)[::2]
    require(len(ops)==3 and min(ops)>0, "missing hardware completions")
    streams = re.findall(r"SAVE stream=(\[[^\]]+\]) retries=(\[[^\]]+\])", text)
    require(len(streams)<=1,"duplicate grouped counters")
    groups, retries = map(json.loads, streams[0]) if streams else ([0]*4, [0]*2)
    require(len(groups)==4 and len(retries)==2 and min(groups+retries)>=0,"invalid counters")
    reads, read_pages, writes, write_pages = groups
    require(reads<=read_pages<=ops[0] and writes<=write_pages<=ops[1],"invalid group lengths")
    controls_total = sum(ops) - read_pages - write_pages + reads + writes
    require(controls_total==counts["fs_block"]==counts["block_driver"],"unreconciled physical operations")
    require(fields["put"]==fields["take"],"outstanding mailbox item")
    application_pages=fields["put"]-ops[0]-ops[1]-reads-writes
    require(application_pages>=0, "missing successful page transfers")
    hz=int(re.search(r"BLOC memoire [^\n]* hz=(\d+)",text)[1])
    controls=json.loads(re.search(r"SAVE controles_locaux=(\[[^\n]+\])",text)[1])
    asynchronous=json.loads(re.search(r"SAVE asynchrones=(\[[^\n]+\])",text)[1])
    require(len(asynchronous)==3,"missing asynchronous counts")
    total=sum(counts.values())+fields["dons"]
    return dict(roles=roles,groups=groups,mailbox_retries=retries,application_pages=application_pages,acknowledged_gifts=fields["dons"],round_trips=counts,total_with_acknowledged_gifts=total,local_controls=controls, asynchronous=dict(zip(("deposit","eof","notification"),asynchronous)),
                puts=fields["put"],takes=fields["take"],disk_ops=dict(zip(("read","write","flush"),ops)),
                bytes_source=row["octets"],guest_save_ms=round(1000*fields["duree"]/hz,3),
                wall_save_ms=row["wall_save_ms"],passes_ipc=total<=64,passes_time=row["wall_save_ms"]<1000)

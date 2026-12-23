"""Source-only socket recovery: compare exact v706 discover with column projection."""
import csv, json, pathlib, statistics, tempfile,time
from unittest.mock import patch
import v706_selectable_bonus_effect_candidates as v
BASE=v.rows
EXTRA={"ItemBonus":("ID","Value_1","Value_2"),"ItemBonusTreeNode":("ID",*v.NODE_CONTEXT_FIELDS)}
def projected(path,table):
    # Exact DictReader semantics for the only keys actually used by discover.
    # Preserve short-row None, public absence of optional keys, duplicate last-header-wins.
    p=pathlib.Path(path)
    v.need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=v.MAX_BYTES[table],"BONUS_SOURCE_SIZE:"+table)
    with p.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.reader(f); header=next(reader,None) or []
        v.need(set(v.COLUMNS[table])<=set(header),"BONUS_SOURCE_COLUMNS:"+table)
        indexes={k:i for i,k in enumerate(header) if k in set(v.COLUMNS[table]+EXTRA.get(table,()))}
        keys=tuple(indexes);inds=tuple(indexes.values())
        i=0
        for row in reader:
            if not row:continue
            v.need(i<v.MAX_ROWS,"BONUS_SOURCE_ROW_LIMIT:"+table);i+=1
            if len(row)>=len(header):
                yield dict(zip(keys,(row[j] for j in inds)))
            else:yield {k:row[j] if j<len(row) else None for k,j in indexes.items()}
def make(root,n):
    files={}
    for table in v.COLUMNS:
        p=root/(table+".csv");files[table]=p
        keys=tuple(dict.fromkeys(v.COLUMNS[table]+EXTRA.get(table,())))
        # 8 irrelevant columns deliberately present, source-sized rather than huge artificial text.
        header=keys+tuple("unused"+str(j) for j in range(8))
        with p.open("w",newline="",encoding="utf-8-sig") as f:
            w=csv.writer(f);w.writerow(header)
            for i in range(1,n+1):
                if table=="ItemBonus":
                    d={"ParentItemBonusListID":i,"Type":6 if i%100==1 else 23 if i%100==2 else 4,
                       "Value_0":1 if i%100==1 else i if i%100==2 else 0,"ID":i,"Value_1":0,"Value_2":0}
                elif table=="ItemBonusListGroupEntry":d={"ItemBonusListGroupID":i,"ItemBonusListID":i}
                elif table=="ItemBonusTreeNode":
                    d={"ParentItemBonusTreeID":i,"ChildItemBonusTreeID":0,"ChildItemBonusListID":i,"ChildItemBonusListGroupID":0,"ID":i,**dict.fromkeys(v.NODE_CONTEXT_FIELDS,0)}
                else:d={"ItemID":i,"ItemBonusTreeID":i}
                w.writerow([d.get(k,"unused") for k in header])
    return files
def main():
    trials=[]
    with tempfile.TemporaryDirectory() as t:
        files=make(pathlib.Path(t),30000)
        ids={1,2,101,102,201,202}
        expected=v.discover(ids,files)
        for mode in "ABBAAB":
            with patch.object(v,"rows",BASE if mode=="A" else projected):
                t=time.perf_counter();actual=v.discover(ids,files);sec=time.perf_counter()-t
            assert actual==expected
            trials.append({"mode":mode,"seconds":sec})
        p=files["ItemBonus"];old=p.read_bytes()
        p.write_bytes(old.replace(b"1,6,1",b"1,x,1",1))
        errs=[]
        for fn in (BASE,projected):
            with patch.object(v,"rows",fn):
                try:v.discover(ids,files);errs.append(None)
                except v.BonusReviewBlocked as e:errs.append(str(e))
        assert errs[0]==errs[1] and errs[0] is not None,errs
        print(json.dumps({"rows_per_table":30000,"bytes":sum(p.stat().st_size for p in files.values()),"trials":trials,"medians":{m:statistics.median(x["seconds"] for x in trials if x["mode"]==m) for m in "AB"},"full_discover_equal":True,"malformed_error_equal":errs[0],"native_calls":0},indent=2))
if __name__=="__main__":main()

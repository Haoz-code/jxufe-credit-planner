"""Fictional fixtures for term-scoped questions (no student materials or network)."""
import json,unittest,zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from term_qa import notice,classes,read_selection
from ingest import term_marks,display_date,schedule
from plan import build

class TermTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.header='学期\t课程名称\t课程编码\t课程学分\t教学班号\t授课教师\t上课时间\t教室\t开课校区\t选课对象\n'
        self.row='271\t虚构选修课\tDEMO1\t2\t003\t示例老师\t1-8周(单) 二[1-2]\t示例楼\t东区\t示例学院\n'
        self.source=self.write('学期课表.tsv',self.header+self.row+self.row.replace('271','262').replace('003','004'))
        self.audit={'semester':'271','current':[dict(id='A',name='示例课甲',section='01',time='1-10周(双) 二[1-2]')]}
    def write(self,name,txt):
        f=self.root/name;f.write_text(txt,encoding='utf8');return f
    def test_course_and_campus(self):
        d=classes(self.source,'271',course='DEMO1',section='3',campus='东',teacher='示例',day='二')
        self.assertEqual(d['hits'],1)
        self.assertEqual(d['results'][0]['scope'],'示例学院')
        self.assertEqual(d['results'][0]['comparison'],'个人课表待补')
        self.assertEqual(classes(self.source,'271',campus='西区')['hits'],0)
    def test_wrong_term_and_old_index(self):
        self.assertEqual(term_marks('2027—2028学年第一学期选课安排'),{'271'})
        self.assertEqual(term_marks('2026-2027学年第二阶段'),{'26S'})
        with self.assertRaises(ValueError):classes(None,'271')
        with self.assertRaises(ValueError):classes(self.source,'272')
        with self.assertRaises(ValueError):classes(self.source,'262',audit=self.audit)
        with self.assertRaises(ValueError):notice(self.write('262学期选课通知.txt','本次安排'),'271')
    def test_overlap(self):
        self.assertEqual(classes(self.source,'271',audit=self.audit)['results'][0]['comparison'],'已知时段未冲突')
        self.audit['current'][0]['time']='5-9周 二[2-3]'
        obj=classes(self.source,'271',audit=self.audit)['results'][0]
        self.assertIn('第 5 周',obj['clashes'][0])
        self.assertEqual(obj['comparison'],'上课冲突')
    def test_duplicate_slot_and_same_section(self):
        f=self.write('多时段.tsv',self.header+self.row+self.row.replace('1-8周(单)','9-12周'))
        self.audit['current'][0].update(id='DEMO1',section='0800-003')
        z=classes(f,'271',audit=self.audit);self.assertEqual(z['hits'],1)
        self.assertEqual(len(z['results'][0]['positions']),2)
        self.assertEqual(z['results'][0]['selection'],'同班已选')
    def test_uncertain_fields(self):
        f=self.write('缺时间.tsv',self.header+self.row.replace('1-8周(单) 二[1-2]','待定'))
        self.assertEqual(classes(f,'271',audit=self.audit)['results'][0]['comparison'],'时间待核')
        self.audit['rejected']=[dict(role='selection',term='271')]
        self.assertEqual(classes(self.source,'271',audit=self.audit)['results'][0]['comparison'],'时间待核')
    def test_target_course_without_credit(self):
        f=self.write('简表.tsv','课程名称\t上课时间\t班号\n课程乙\t3-6周 周五第5-6节\t05')
        self.assertEqual(classes(f,'271',course='课程乙')['hits'],1)
        with self.assertRaises(ValueError):list(schedule(f,'271'))
    def test_notice(self):
        f=self.write('选课时间.txt','2027-2028学年第一学期选课通知\n第一轮 6 月 12 日开始\n第二轮 6 月 18 日通识选修\n不允许跨校区。')
        r=notice(f,'271',['第二轮','通识'],1)['results'][0]
        self.assertIn('6 月 18 日',r['evidence']);self.assertEqual(r['position'],'第 3 行')
        self.assertIn('不允许',r['after'][1])
        self.assertEqual(notice(f,'271',['第三轮'])['hits'],0)
        with self.assertRaises(ValueError):notice(f,'262')
    def test_docx(self):
        path=self.root/'271学期通知.docx'
        with zipfile.ZipFile(path,'w') as z:
            z.writestr('word/document.xml','<w:document xmlns:w="urn:w"><w:body><w:p><w:r><w:t>示例通告</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:t>轮次</w:t></w:tc><w:tc><w:t>时间</w:t></w:tc></w:tr><w:tr><w:tc><w:t>第二轮</w:t></w:tc><w:tc><w:t>9月8日</w:t></w:tc></w:tr></w:tbl></w:body></w:document>')
        r=notice(path,'271',['第二轮'])['results'][0];self.assertIn('9月8日',r['evidence']);self.assertEqual(r['position'],'表 1 第 2 行')
    def test_xlsx_merged_date(self):
        path=self.root/'271学期时间安排.xlsx'
        with zipfile.ZipFile(path,'w') as z:
            z.writestr('xl/workbook.xml','<workbook xmlns:r="urn:r"><sheets><sheet name="场次" r:id="t"/></sheets></workbook>')
            z.writestr('xl/_rels/workbook.xml.rels','<Relationships><Relationship Id="t" Target="worksheets/sheet.xml"/></Relationships>')
            z.writestr('xl/styles.xml','<styleSheet><cellXfs><xf numFmtId="0"/><xf numFmtId="14"/><xf numFmtId="20"/></cellXfs></styleSheet>')
            z.writestr('xl/worksheets/sheet.xml','<worksheet><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>第二轮</t></is></c><c r="B1" s="1"><v>46023</v></c></row><row r="2"><c r="B2" s="2"><v>0.375</v></c></row></sheetData><mergeCells><mergeCell ref="A1:A2"/></mergeCells></worksheet>')
        d=notice(path,'271',['第二轮'])
        self.assertEqual(d['hits'],2);self.assertIn('09:00',d['results'][1]['evidence'])
        self.assertIn('2026-01-01',d['results'][0]['evidence'])
        self.assertEqual(display_date(1,True),'1904-01-02')
    def test_conflicting_id(self):
        f=self.write('错误表.tsv',self.header+self.row.replace('虚构选修课','[OTHER]虚构选修课'))
        with self.assertRaises(ValueError):classes(f,'271')
    def test_import_wrong_source(self):
        f=self.write('262学期预排.tsv',self.header+self.row)
        self.write('课程.tsv','学期\t课程\t学分\t状态\t上课时间\n271\t[A]甲\t1\t选中\t1-16周 一[5-6]')
        d=build(dict(major='示例专业',year=2025,campus='东区',term='271',study_term='262',selection='课程.tsv',schedule=f.name,targets={'示例类':2},mapping={'A':['示例类','测试']}),self.root)
        self.assertEqual(d['candidates'],[]);self.assertTrue(any('课表未采用' in r for r in d['issues']))
    def test_secondary_meeting_clash(self):
        f=self.write('271学期排课.tsv',self.header+self.row+self.row.replace('1-8周(单) 二[1-2]','9-15周 三[3-4]'))
        self.write('正选.tsv','学期\t课程\t学分\t状态\t上课时间\n271\t[A]课甲\t1\t选中\t9-15周 三[4-5]')
        d=build(dict(major='示例专业',year=2025,campus='东区',term='271',study_term='262',selection='正选.tsv',schedule=f.name,targets={'示例类':3},mapping={'A':['示例类','测试'],'DEMO1':['示例类','测试']}),self.root)
        self.assertFalse(d['candidates']);self.assertTrue(d['conflicts'])
        self.assertIn('第 9 周',d['conflicts'][0][6])
    def test_builtin(self):
        self.assertEqual(classes(None,'262',course='无此虚构课Z')['hits'],0)
    def test_selection_only(self):
        p=self.write('本学期正选.tsv','学期\t课程\t学分\t选课状态\t上课时间\n271\t[X]课甲\t3\t选中\t3-6周 二[1-2]\n271\t[Y]课乙\t2\t选中\t1-5周 二[1-2]\n271\t[Y]课乙\t2\t已退选\t1-5周 二[1-2]')
        a=read_selection(p,'271')
        self.assertEqual([r['id'] for r in a['current']],['X'])
        self.assertEqual(classes(self.source,'271',audit=a)['results'][0]['comparison'],'上课冲突')
        with self.assertRaises(ValueError):read_selection(p,'262')
if __name__=='__main__':unittest.main()

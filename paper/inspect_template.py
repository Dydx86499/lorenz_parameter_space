from lxml import etree as e
import zipfile,glob,re
z=zipfile.ZipFile(glob.glob('../../paper/*.docx')[0])
def xml(s):return e.fromstring(z.read('word/'+s+'.xml'))
D=xml('document')
S=xml('styles')
def short(p):return re.sub(' xmlns[^=]*="[^"]+"|w:rsid[^=]+="[^"]*"|w14:paraId="[^"]*"|w14:textId="[^"]*"|w:','',e.tostring(p,encoding='unicode'))
P=list(D.find('{*}body'))
if __name__=='__main__':
 for i in [0,1,2,3,4,5,6,7,8,16,24,29,87,90,92,102,103,105,106]:
  print(i,short(P[i])[:1150])
 for i in ['header1','header2','header3','footer1','footer2','footnotes']:print(i,short(xml(i))[:620])
 for st in S.findall('{*}style'):
  if st.get('{'+S.nsmap['w']+'}styleId') in ('1','2','3','14','15'):print(short(st))

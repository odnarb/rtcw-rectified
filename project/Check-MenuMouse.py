from pathlib import Path
import os, subprocess

root=Path(__file__).resolve().parents[1]
source=(root/'iortcw-master/SP/code/ui/ui_main.c').read_bytes().decode('latin1').replace('\r\n','\n')
start=source.index('static int UI_ScaleMouseDelta(')
end=source.index('void UI_LoadNonIngame(',start)
work=Path(__file__).parent
prefix=r'''
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#define SCREEN_WIDTH 640
#define SCREEN_HEIGHT 480
typedef struct { float value; } vmCvar_t;
static vmCvar_t ui_mouseSensitivity;
static float ui_mouseRemainderX, ui_mouseRemainderY;
static struct { struct { float xscale, yscale; int cursorx, cursory; } uiDC; } uiInfo;
static int moves, hoverx, hovery;
static void trap_Cvar_Update(vmCvar_t *cvar) { (void)cvar; }
static int Menu_Count(void) { return 1; }
static void Display_MouseMove(void *unused,int x,int y) { (void)unused; moves++; hoverx=x; hovery=y; }
typedef union { float f; int i; unsigned int ui; } floatint_t;
'''
math_source=(root/'iortcw-master/SP/code/qcommon/q_math.c').read_bytes().decode('latin1').replace('\r\n','\n')
math_start=math_source.index('int Q_isnan( float x )')
math_end=math_source.index('\n}',math_start)+2
prefix+=math_source[math_start:math_end]+'\n'
tests=r'''
static void reset(float xscale,float yscale,float sensitivity) {
  uiInfo.uiDC.xscale=xscale; uiInfo.uiDC.yscale=yscale;
  uiInfo.uiDC.cursorx=320; uiInfo.uiDC.cursory=240;
  ui_mouseSensitivity.value=sensitivity;
  ui_mouseRemainderX=ui_mouseRemainderY=0;
  moves=0;
}
static void expect(int x,int y) {
  static int check;
  check++;
  if(uiInfo.uiDC.cursorx!=x || uiInfo.uiDC.cursory!=y) fprintf(stderr,"Check %d: got %d,%d expected %d,%d\n",check,uiInfo.uiDC.cursorx,uiInfo.uiDC.cursory,x,y);
  assert(uiInfo.uiDC.cursorx==x); assert(uiInfo.uiDC.cursory==y);
  assert(hoverx==x && hovery==y);
}
int main(void) {
  int i;
  reset(3,3,1); _UI_MouseEvent(30,-15); expect(330,235);
  reset(1,1,1); _UI_MouseEvent(30,-15); expect(350,225);
  reset(4,3,1); _UI_MouseEvent(40,30); expect(330,250);
  reset(4.5f,4.5f,1); _UI_MouseEvent(45,45); expect(330,250);
  reset(3,3,1); for(i=0;i<6;i++) _UI_MouseEvent(1,1); expect(322,242);
  reset(3,3,1); for(i=0;i<6;i++) _UI_MouseEvent(-1,-1); expect(318,238);
  reset(3,3,1); _UI_MouseEvent(1,-1); _UI_MouseEvent(-1,1); expect(320,240);
  assert(ui_mouseRemainderX==0 && ui_mouseRemainderY==0);
  reset(3,3,1); uiInfo.uiDC.cursorx=uiInfo.uiDC.cursory=0;
  _UI_MouseEvent(-1,-1); assert(ui_mouseRemainderX==0 && ui_mouseRemainderY==0);
  for(i=0;i<3;i++) _UI_MouseEvent(1,1); expect(1,1);
  reset(3,3,1); uiInfo.uiDC.cursorx=640; uiInfo.uiDC.cursory=480;
  _UI_MouseEvent(1,1); assert(ui_mouseRemainderX==0 && ui_mouseRemainderY==0);
  for(i=0;i<3;i++) _UI_MouseEvent(-1,-1); expect(639,479);
  reset(3,3,0.5f); _UI_MouseEvent(30,30); expect(325,245);
  ui_mouseSensitivity.value=2; _UI_MouseEvent(30,30); expect(345,265);
  reset(0,0,1); _UI_MouseEvent(5,-5); expect(325,235);
  reset(3,3,-1); _UI_MouseEvent(30,30); expect(330,250);
  reset(3,3,0); _UI_MouseEvent(30,30); expect(330,250);
  reset(3,3,11); _UI_MouseEvent(30,30); expect(330,250);
  reset(3,3,NAN); _UI_MouseEvent(30,30); expect(330,250);
  reset(3,3,INFINITY); _UI_MouseEvent(30,30); expect(330,250);
  reset(3,3,-INFINITY); _UI_MouseEvent(30,30); expect(330,250);
  reset(3,3,1); _UI_MouseEvent(30000,30000); expect(640,480);
  _UI_MouseEvent(-30000,-30000); expect(0,0);
  puts("PASS: native/legacy/stretched/4K scales; slow positive/negative movement; cancellation; edge reversal; live menu sensitivity; invalid-value fallback; clamping; hit-test coordinates.");
  return 0;
}
'''
test_source=work/'rtcw_menu_mouse_test.c'
test_exe=work/'rtcw_menu_mouse_test.exe'
test_source.write_text(prefix+source[start:end]+tests,encoding='ascii')
gcc=root/'project/tools/w64devkit/bin/gcc.exe'
compiler_env=os.environ.copy()
compiler_env['PATH']=str(gcc.parent)+os.pathsep+compiler_env.get('PATH','')
subprocess.run([str(gcc),'-std=c99','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-O3','-ffast-math',str(test_source),'-o',str(test_exe)],check=True,env=compiler_env)
subprocess.run([str(test_exe)],check=True)
assert '{ &ui_mouseSensitivity, "ui_mouseSensitivity", "1", CVAR_ARCHIVE }' in source
assert 'ui_mouseRemainderX = ui_mouseRemainderY = 0.0f;' in source
print('PASS: menu sensitivity is archived and movement remainders reset at UI initialization.')

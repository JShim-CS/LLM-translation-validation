//possibly from data race bench (https://github.com/LLNL/dataracebench)
#include<stdio.h>
int aa[100][100];
int main(int argc, char *argv[])
{
  int i,j;
  for (i=0;i<100;i++)
    for (j=0;j<100;j++)
      aa[i][j]=aa[i][j]+1;
  return 0;
}

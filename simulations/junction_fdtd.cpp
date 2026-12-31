// Dimensionless Yee update, c=1. Input and propagation distances in nm.
// This is an exploratory benchmark. The sponge is not a matched layer.
#include <algorithm>
#include <cmath>
#include <complex>
#include <iostream>
#include <fstream>
#include <vector>
using namespace std;
using Z=complex<double>;
using Field=vector<float>;
int main(int argc, char **argv){
    double dx,pad,travel,nd,ns,nb,lambda;
    int nx;
    if(!(cin>>dx>>pad>>travel>>nd>>ns>>nb>>lambda>>nx) ||
       dx<10 || dx>60 || pad<750 || pad>2000 || travel<80000 || travel>300000 ||
       nx!=int(ceil(27000/dx)) || min({nd,ns,nb})<1 || lambda<500) return 2;
    const double S=.54, dt=dx*S, w=2*M_PI/lambda;
    const int ny=2*ceil(pad/dx), nz=ny, m=ny*nz, n=m*nx;
    Field a(n),b(n),ex(n),ey(n),ez(n),hx(n),hy(n),hz(n),source(m);
    auto fillfrac=[&](double x,double lo,double hi){
        return max(0.,min(x+.5*dx,hi)-max(x-.5*dx,lo))/dx;
    };
    for(int i=0;i<nx;i++){
        double wd,ws,h,gap,offset;
        if(!(cin>>wd>>ws>>h>>gap>>offset) || min({wd,ws,h,gap})<0) return 2;
        for(int j=0;j<ny;j++) for(int k=0;k<nz;k++){
            int q=j*nz+k,p=i*m+q;
            double y=(j+.5-ny/2)*dx,z=(k+.5-nz/2)*dx;
            double eps=1+(nd*nd-1)*fillfrac(y,-wd/2,wd/2)*fillfrac(z,gap,gap+h);
            if(ws>0) eps+=(ns*ns-1)*fillfrac(z,-100,0)*fillfrac(y,offset-ws/2,offset+ws/2)
                         +(nb*nb-1)*fillfrac(z,-1e6,-100);
            double dist=dx*min({i,j,k,nx-1-i,ny-1-j,nz-1-k});
            a[p]=exp(-dt*.055*pow(max(0.,1-dist/360),3));
            b[p]=S/eps;
            if(i==0) source[q]=exp(-(y*y+pow(z-96.5,2))/18000);
        }
    }
    // Tangential E at x_i, H interpolated from adjacent half-cells.
    vector<Z> yE(2*m),zE(2*m),yH(2*m),zH(2*m);
    int src=round(850/dx), planes[]={int(round(1700/dx)),int(round(25700/dx))};
    auto flux=[&](int l){
        double sum=0;
        for(int q=l*m;q<(l+1)*m;q++)
            sum+=real(yE[q]*conj(zH[q])-zE[q]*conj(yH[q]));
        return sum;
    };
    int steps=ceil(travel/dt);
    for(int t=1;t<=steps;t++){
        // Frozen transverse boundary cells, surrounded by 360 nm absorber.
        #pragma omp parallel for schedule(static)
        for(int i=1;i<nx-1;i++) for(int j=1;j<ny-1;j++){
            #pragma omp simd
            for(int k=1;k<nz-1;k++){
                int p=i*m+j*nz+k;
                hx[p]=a[p]*(hx[p]+S*(ey[p+1]-ey[p]-ez[p+nz]+ez[p]));
                hy[p]=a[p]*(hy[p]+S*(ez[p+m]-ez[p]-ex[p+1]+ex[p]));
                hz[p]=a[p]*(hz[p]+S*(ex[p+nz]-ex[p]-ey[p+m]+ey[p]));
            }
        }
        #pragma omp parallel for schedule(static)
        for(int i=1;i<nx-1;i++) for(int j=1;j<ny-1;j++){
            #pragma omp simd
            for(int k=1;k<nz-1;k++){
                int p=i*m+j*nz+k;
                ex[p]=a[p]*(ex[p]+b[p]*(hz[p]-hz[p-nz]-hy[p]+hy[p-1]));
                ey[p]=a[p]*(ey[p]+b[p]*(hx[p]-hx[p-1]-hz[p]+hz[p-m]));
                ez[p]=a[p]*(ez[p]+b[p]*(hy[p]-hy[p-m]-hx[p]+hx[p-nz]));
            }
        }
        double u=t*dt-6000, pulse=sin(w*u)*exp(-.5*pow(u/1150,2));
        for(int j=1;j<ny-1;j++) for(int k=1;k<nz-1;k++)
            ey[src*m+j*nz+k]+=source[j*nz+k]*pulse;
        Z e=polar(1.,w*t*dt), h=polar(.5,w*(t-.5)*dt);
        for(int l=0;l<2;l++) for(int q=0;q<m;q++){
            int p=planes[l]*m+q,r=l*m+q;
            yE[r]+=e*double(ey[p]); zE[r]+=e*double(ez[p]);
            yH[r]+=h*double(hy[p]+hy[p-m]); zH[r]+=h*double(hz[p]+hz[p-m]);
        }
        if(t==steps*4/5 || t==steps){
            if(argc==2){
                ofstream file(string(argv[1])+(t==steps?".final":".early"));
                file.precision(16);
                for(int l=0;l<2;l++) for(int q=0;q<m;q++){
                    int r=l*m+q;
                    file<<S/b[planes[l]*m+q];
                    for(auto v:{yE[r],zE[r],yH[r],zH[r]})
                        file<<" "<<real(v)<<" "<<imag(v);
                    file<<"\n";
                }
                if(!file) return 3;
            }
            cout.precision(15);
            cout<<flux(0)<<" "<<flux(1)<<"\n";
        }
    }
}

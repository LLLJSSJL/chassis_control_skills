function outDir = ms_blf_demo(parentDir)
% Synthetic CAN example. Requires Vehicle Network Toolbox, no Simulink or hardware.
if nargin==0, parentDir = pwd; end
assert(isfolder(parentDir),'MS:Parent','Choose a writable existing parent directory.');
outDir = tempname(parentDir);
[ok,msg] = mkdir(outDir);
assert(ok,'MS:Directory','Cannot create demo directory: %s',msg);
dbc = fullfile(outDir,'demo.dbc');
blf = fullfile(outDir,'demo.blf');
writeDemoDatabase(dbc);
% Integer raw values with independently known DBC scale and offset.
raw = [100;110;130;135;120;90;80;85;95;100];
t = [0;.01;.02;.04;.05;.06;.07;.09;.10;.11];
messages = canMessageTimetable(canMessage(256,false,8));
messages = messages(ones(numel(raw),1),:);
messages.Time = seconds(t);
for k = 1:numel(raw)
    messages.Data{k} = uint8([raw(k) zeros(1,7)]);
end
blfwrite(blf,messages,1,'CAN');
sel.Message = 'DriveStatus';
sel.Signals = {'Torque'};
p.Signals = {'Torque'};
p.Labels = {'Measured torque (synthetic)'};
p.Unit = 'Torque (N m)';
p.File = 'torque';
[f,r] = ms_blf_plot(blf,1,dbc,sel,p,fullfile(outDir,'plots'));
assert(height(f)==numel(t) && r.Frames(1)==numel(t),'MS:DemoCount','Unexpected frame count.');
assert(max(abs(f.Time_s-t))<1e-6,'MS:DemoTime','Native timestamps changed.');
assert(isequal(f.Torque,raw*0.5-50),'MS:DemoScale','Check DBC scaling.');
for ext = {'.png','.pdf','.fig'}
    assert(isfile(fullfile(outDir,'plots',['torque' ext{1}])),'MS:DemoPlot','Plot missing.');
end
fprintf('BLF_PLOT_OK | %d frames | %s\n',height(f),outDir);
end

function writeDemoDatabase(file)
fid = fopen(file,'wt');
assert(fid>=0,'MS:DemoDBC','Cannot write demo DBC.');
guard = onCleanup(@()fclose(fid));
fprintf(fid,'VERSION ""\n\nNS_ :\n\nBS_:\n\nBU_: ECU Tester\n\n');
fprintf(fid,'BO_ 256 DriveStatus: 8 ECU\n');
fprintf(fid,' SG_ Torque : 0|8@1+ (0.5,-50) [-50|77.5] "Nm" Tester\n\n');
end

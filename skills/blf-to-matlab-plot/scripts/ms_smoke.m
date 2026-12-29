function ms_smoke(runDir)
% Synthetic sparse CSV -> two Simulink runs -> MAT/CSV -> PNG/PDF/FIG.
% Run via ms_run_job for status and a unique output directory.
file = fullfile(runDir,'input.csv');
T = table([12;12.002;12.012;12.021;12.032;12.042;12.052], ...
    [NaN;1;2;NaN;4;NaN;6],[7;NaN;NaN;8;NaN;9;12], ...
    'VariableNames',{'Hardware Time','Motor.RPM','Wheel.Speed'});
writetable(T,file);
specs(1) = struct('Name','u','Column','RPM','Scale',1,'Offset',0);
specs(2) = struct('Name','wheel','Column','Speed','Scale',1,'Offset',0);
[signals,meta] = ms_import_csv(file,'Hardware Time',1,0.010,specs);
assert(isequal(signals.u.Data,[1;2;2;4;4;6]),'ZOH motor data differ.');
assert(isequal(signals.wheel.Data,[7;7;8;8;9;12]),'ZOH wheel data differ.');
assert(abs(meta.stopSeconds-.05)<1e-12);
assert(meta.sourceRows.u(3)==3 && abs(meta.ageSeconds.u(3)-.01)<1e-12);
model = 'MSkillSyntheticSmoke';
assert(~bdIsLoaded(model), 'Close an existing synthetic test or change its name.');
load_system('simulink');
new_system(model);
modelGuard = onCleanup(@()closeIfLoaded(model));
add_block('simulink/Sources/From Workspace',[model '/Input'], ...
    'VariableName','u','Interpolate','off','OutputAfterFinalValue','Holding final value');
add_block('simulink/Math Operations/Gain',[model '/Gain'],'Gain','gainValue');
add_block('simulink/Sinks/Terminator',[model '/Terminator']);
add_line(model,'Input/1','Gain/1');
add_line(model,'Gain/1','Terminator/1');
port = get_param([model '/Gain'],'PortHandles');
set_param(port.Outport,'DataLogging','on','DataLoggingNameMode','Custom','DataLoggingName','gain');
set_param(model,'Solver','FixedStepDiscrete','FixedStep','0.01','StartTime','0');
modelFile = fullfile(runDir,[model '.slx']);
save_system(model,modelFile);
close_system(model,0);
for k = 1:2
    cases(k).Name = sprintf('Gain %d',k);
    cases(k).Variables = struct('u',signals.u,'gainValue',k);
    cases(k).StopTime = meta.stopSeconds;
end
[data,stats] = ms_run_cases(modelFile,cases,{'gain'},fullfile(runDir,'results'),version('-release'));
assert(all(stats.Samples==6),'Expected six fixed-step samples per case.');
for k = 1:2
    sel = data.Case==string(cases(k).Name);
    assert(isequal(data.Value(sel),k*signals.u.Data) && all(abs(data.Time_s(sel)-meta.time)<1e-12));
end
ms_plot_runs(data,{'Gain 1','Gain 2'},'Scaled amplitude',fullfile(runDir,'sweep'));
for ext = {'.png','.pdf','.fig'}
    assert(isfile(fullfile(runDir,['sweep' ext{1}])));
end
fprintf('SIM_PLOT_OK %s | two cases, six samples each, PNG/PDF/FIG\n',version('-release'));
end

function closeIfLoaded(model)
if bdIsLoaded(model)
    close_system(model,0);
end
end
